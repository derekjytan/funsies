/*
 * Copyright © 2026 Stripe, LLC. All rights reserved.
 * PROPRIETARY AND CONFIDENTIAL.
 */

#ifndef CPR_H
#define CPR_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
/* Exported define -----------------------------------------------------------*/
/* Exported types ------------------------------------------------------------*/
/**
 * @brief HTTP response returned by the C libcurl wrapper.
 */
typedef struct {
    long status_code; /* HTTP response status code. */
    char *body;       /* Heap-allocated response body text. */
} cpr_response_t;

/* Exported constants --------------------------------------------------------*/
/* Exported macro ------------------------------------------------------------*/
/* Exported functions ------------------------------------------------------- */
/**
 * @brief Initialize global libcurl state for the wrapper.
 * @return 0 on success, -1 on failure.
 */
int cpr_init(void);

/**
 * @brief Shut down global libcurl state for the wrapper.
 */
void cpr_shutdown(void);

/**
 * @brief Perform an HTTP GET against the wrapper base URL plus a path.
 * @param[in] api_key Optional bearer token. Pass NULL or empty for no auth.
 * @param[in] path URL path appended to the base URL.
 * @param[out] response Receives the response status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_get(const char *api_key, const char *path, cpr_response_t *response);

/**
 * @brief Perform an HTTP GET against a fully qualified URL.
 * @param[in] url Absolute URL to request.
 * @param[out] response Receives the response status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_get_url(const char *url, cpr_response_t *response);

/**
 * @brief Perform an application/x-www-form-urlencoded POST.
 * @param[in] api_key Optional bearer token. Pass NULL or empty for no auth.
 * @param[in] path URL path appended to the base URL.
 * @param[in] form_body Null-terminated form body.
 * @param[out] response Receives the response status code and body.
 * @return 0 on success, -1 on failure.
 */
int cpr_post_form(const char *api_key, const char *path, const char *form_body, cpr_response_t *response);

/**
 * @brief Free fields owned by a response structure.
 * @param[in] response Response object to clear.
 */
void cpr_free_response(cpr_response_t *response);

/**
 * @brief URL encode a string
 * @param[in] text Input text to encode.
 * @param[out] out_encoded Receives the encoded text.
 * @param[in] out_encoded_size Size of the output buffer, including null terminator.
 * @return 0 on success, -1 on failure.
 */
int cpr_url_encode(const char *text, char *out_encoded, int out_encoded_size);

#ifdef __cplusplus
}
#endif

#endif  // CPR_H
