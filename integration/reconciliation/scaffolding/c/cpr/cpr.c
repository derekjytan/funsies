/*
 * Copyright © 2026 Stripe, LLC. All rights reserved.
 * PROPRIETARY AND CONFIDENTIAL.
 */

/* Includes ------------------------------------------------------------------*/
#include "cpr.h"

#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Private define ------------------------------------------------------------*/
#define CPR_BASE_URL "https://reconciliation-uw5gplbdim.stripesandbox.com"
#define CPR_MAX_API_KEY_LENGTH 256U

/* Private typedef -----------------------------------------------------------*/
/**
 * @brief Growable byte buffer used while receiving HTTP bodies.
 */
typedef struct {
    char *data;       /* Heap buffer storing the response body. */
    size_t length;    /* Number of bytes currently used. */
    size_t capacity;  /* Total allocated byte capacity. */
} cpr_string_buffer_t;

/* Private variables ---------------------------------------------------------*/
/* Private function ----------------------------------------------------------*/
/**
 * @brief Duplicate a null-terminated string.
 * @param[in] text Source string to copy.
 * @return Newly allocated copy on success, NULL on failure.
 */
static char *duplicate_text(const char *text);

/**
 * @brief Initialize a temporary receive buffer.
 * @param[out] buffer Buffer to initialize.
 */
static void cpr_string_buffer_init(cpr_string_buffer_t *buffer);

/**
 * @brief Release memory owned by a receive buffer.
 * @param[in] buffer Buffer to clear.
 */
static void cpr_string_buffer_free(cpr_string_buffer_t *buffer);

/**
 * @brief Ensure a receive buffer has enough capacity.
 * @param[in,out] buffer Buffer to grow.
 * @param[in] required_capacity Minimum required capacity.
 * @return 0 on success, -1 on failure.
 */
static int cpr_string_buffer_reserve(cpr_string_buffer_t *buffer, size_t required_capacity);

/**
 * @brief Append raw bytes to a receive buffer.
 * @param[in,out] buffer Buffer to append into.
 * @param[in] text Byte range to append.
 * @param[in] length Number of bytes to append.
 * @return 0 on success, -1 on failure.
 */
static int cpr_string_buffer_append_n(cpr_string_buffer_t *buffer, const char *text, size_t length);

/**
 * @brief libcurl body callback that collects response bytes.
 * @param[in] ptr Bytes provided by libcurl.
 * @param[in] size Element size supplied by libcurl.
 * @param[in] nmemb Element count supplied by libcurl.
 * @param[out] userdata Receive buffer passed through CURLOPT_WRITEDATA.
 * @return Number of bytes consumed.
 */
static size_t cpr_write_callback(char *ptr, size_t size, size_t nmemb, void *userdata);

/**
 * @brief Build a base-URL request from a path and dispatch it.
 * @param[in] api_key Optional bearer token.
 * @param[in] path Path appended to the wrapper base URL.
 * @param[in] form_body Optional form body for POST requests.
 * @param[in] is_post Non-zero to send POST, zero to send GET.
 * @param[out] response Receives status code and body.
 * @return 0 on success, -1 on failure.
 */
static int cpr_request(const char *api_key, const char *path, const char *form_body, int is_post,
                       cpr_response_t *response);

/**
 * @brief Dispatch an HTTP request against a fully qualified URL.
 * @param[in] api_key Optional bearer token.
 * @param[in] url Absolute request URL.
 * @param[in] form_body Optional form body for POST requests.
 * @param[in] is_post Non-zero to send POST, zero to send GET.
 * @param[out] response Receives status code and body.
 * @return 0 on success, -1 on failure.
 */
static int cpr_request_url(const char *api_key, const char *url, const char *form_body, int is_post,
                           cpr_response_t *response);

static char *duplicate_text(const char *text) {
    size_t length;
    char *copy;

    if (text == NULL) {
        return NULL;
    }

    length = strlen(text);
    copy = (char *)malloc(length + 1U);
    if (copy == NULL) {
        return NULL;
    }

    memcpy(copy, text, length + 1U);
    return copy;
}
/* Public function -----------------------------------------------------------*/
/**
 * @brief Initialize global libcurl state.
 * @return 0 on success, -1 on failure.
 */
int cpr_init(void) {
    return curl_global_init(CURL_GLOBAL_DEFAULT) == 0 ? 0 : -1;
}

/**
 * @brief Shut down global libcurl state.
 */
void cpr_shutdown(void) {
    curl_global_cleanup();
}

static void cpr_string_buffer_init(cpr_string_buffer_t *buffer) {
    buffer->data = NULL;
    buffer->length = 0;
    buffer->capacity = 0;
}

static void cpr_string_buffer_free(cpr_string_buffer_t *buffer) {
    free(buffer->data);
    buffer->data = NULL;
    buffer->length = 0;
    buffer->capacity = 0;
}

static int cpr_string_buffer_reserve(cpr_string_buffer_t *buffer, size_t required_capacity) {
    char *next_data;
    size_t next_capacity = buffer->capacity == 0 ? 256U : buffer->capacity;

    if (required_capacity <= buffer->capacity) {
        return 0;
    }

    while (next_capacity < required_capacity) {
        next_capacity *= 2U;
    }

    next_data = (char *)realloc(buffer->data, next_capacity);
    if (next_data == NULL) {
        return -1;
    }

    buffer->data = next_data;
    buffer->capacity = next_capacity;
    return 0;
}

static int cpr_string_buffer_append_n(cpr_string_buffer_t *buffer, const char *text, size_t length) {
    if (cpr_string_buffer_reserve(buffer, buffer->length + length + 1U) != 0) {
        return -1;
    }

    memcpy(buffer->data + buffer->length, text, length);
    buffer->length += length;
    buffer->data[buffer->length] = '\0';
    return 0;
}

static size_t cpr_write_callback(char *ptr, size_t size, size_t nmemb, void *userdata) {
    cpr_string_buffer_t *buffer = (cpr_string_buffer_t *)userdata;
    size_t total = size * nmemb;

    if (cpr_string_buffer_append_n(buffer, ptr, total) != 0) {
        return 0U;
    }

    return total;
}

static int cpr_request(const char *api_key, const char *path, const char *form_body, int is_post,
                       cpr_response_t *response) {
    char url[1024];

    if (snprintf(url, sizeof(url), "%s%s", CPR_BASE_URL, path) < 0) {
        return -1;
    }

    return cpr_request_url(api_key, url, form_body, is_post, response);
}

static int cpr_request_url(const char *api_key, const char *url, const char *form_body, int is_post,
                           cpr_response_t *response) {
    CURL *curl = NULL;
    CURLcode curl_result;
    struct curl_slist *headers = NULL;
    cpr_string_buffer_t body;

    cpr_string_buffer_init(&body);
    memset(response, 0, sizeof(*response));

    curl = curl_easy_init();
    if (curl == NULL) {
        return -1;
    }

    curl_easy_setopt(curl, CURLOPT_URL, url);
    curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, cpr_write_callback);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, &body);
    curl_easy_setopt(curl, CURLOPT_USERAGENT, "stripe-reconciliation-c/1.0");

    if (api_key != NULL && api_key[0] != '\0') {
        char authorization_header[CPR_MAX_API_KEY_LENGTH + 32U];

        if (snprintf(authorization_header, sizeof(authorization_header), "Authorization: Bearer %s", api_key) < 0) {
            curl_easy_cleanup(curl);
            cpr_string_buffer_free(&body);
            return -1;
        }

        headers = curl_slist_append(headers, authorization_header);
    }

    if (is_post) {
        headers = curl_slist_append(headers, "Content-Type: application/x-www-form-urlencoded");
        curl_easy_setopt(curl, CURLOPT_POST, 1L);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, form_body);
    }

    if (headers != NULL) {
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    }

    curl_result = curl_easy_perform(curl);
    if (curl_result != CURLE_OK) {
        curl_slist_free_all(headers);
        curl_easy_cleanup(curl);
        cpr_string_buffer_free(&body);
        return -1;
    }

    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &response->status_code);
    response->body = body.data != NULL ? body.data : duplicate_text("");

    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);
    return response->body == NULL ? -1 : 0;
}

/**
 * @brief Perform an HTTP GET against the configured base URL plus path.
 * @param[in] api_key Optional bearer token.
 * @param[in] path Path appended to the base URL.
 * @param[out] response Receives status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_get(const char *api_key, const char *path, cpr_response_t *response) {
    return cpr_request(api_key, path, NULL, 0, response);
}

/**
 * @brief Perform an HTTP GET against a fully qualified URL.
 * @param[in] url Absolute URL to request.
 * @param[out] response Receives status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_get_url(const char *url, cpr_response_t *response) {
    return cpr_request_url(NULL, url, NULL, 0, response);
}

/**
 * @brief Perform an application/x-www-form-urlencoded POST.
 * @param[in] api_key Optional bearer token.
 * @param[in] path Path appended to the base URL.
 * @param[in] form_body Null-terminated form body.
 * @param[out] response Receives status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_post_form(const char *api_key, const char *path, const char *form_body, cpr_response_t *response) {
    return cpr_request(api_key, path, form_body, 1, response);
}

/**
 * @brief Free a response body owned by the wrapper.
 * @param[in] response Response object to clear.
 */
void cpr_free_response(cpr_response_t *response) {
    free(response->body);
    response->body = NULL;
    response->status_code = 0;
}

/**
 * @brief URL encode a string
 * @param[in] text Input text to encode.
 * @param[out] out_encoded Receives the encoded text.
 * @param[in] out_encoded_size Size of the output buffer, including null terminator.
 * @return 0 on success, -1 on failure.
 */
int cpr_url_encode(const char *text, char *out_encoded, int out_encoded_size) {
    CURL *curl = curl_easy_init();
    char *encoded;

    if (curl == NULL) {
        return -1;
    }

    encoded = curl_easy_escape(curl, text, 0);
    if (encoded == NULL) {
        curl_easy_cleanup(curl);
        return -1;
    }

    if (strlen(encoded) >= (size_t)out_encoded_size) {
        curl_free(encoded);
        curl_easy_cleanup(curl);
        return -1;
    }

    strncpy(out_encoded, encoded, out_encoded_size);
    out_encoded[out_encoded_size - 1] = '\0';
    curl_free(encoded);
    curl_easy_cleanup(curl);
    return *out_encoded == '\0' ? -1 : 0;
}
