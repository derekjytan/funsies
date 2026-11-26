/*
 * Copyright © 2026 Stripe, LLC. All rights reserved.
 * PROPRIETARY AND CONFIDENTIAL.
 */

#ifndef JSON_H
#define JSON_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include <stddef.h>
#include <stdio.h>

/* Exported define -----------------------------------------------------------*/
/* Exported types ------------------------------------------------------------*/
/**
 * @brief Supported JSON value categories.
 */
typedef enum {
    JSON_TYPE_NULL = 0, /* JSON null literal. */
    JSON_TYPE_BOOL,     /* JSON boolean literal. */
    JSON_TYPE_NUMBER,   /* JSON number token. */
    JSON_TYPE_STRING,   /* JSON string token. */
    JSON_TYPE_ARRAY,    /* JSON array container. */
    JSON_TYPE_OBJECT    /* JSON object container. */
} json_type_t;

/**
 * @brief Opaque JSON value node.
 */
typedef struct json_value json_value_t;

/**
 * @brief One key/value entry inside a JSON object.
 */
typedef struct {
    char *key;          /* Heap-allocated object member name. */
    json_value_t *value; /* Owned value for this member. */
} json_object_entry_t;

/**
 * @brief Dynamic string list used internally by the JSON package.
 */
typedef struct {
    char **items;     /* Heap array of string pointers. */
    size_t count;     /* Number of populated strings. */
    size_t capacity;  /* Allocated string pointer slots. */
} json_string_buffer_t;

/**
 * @brief Generic JSON value tree node.
 */
struct json_value {
    json_type_t type; /* Active JSON value category. */
    union {
        int boolean; /* Non-zero for true, zero for false. */
        double number; /* Parsed numeric value. */
        char *string; /* Heap-allocated decoded UTF-8 string. */
        struct {
            json_value_t **items; /* Heap array of child values. */
            size_t count;         /* Number of populated child values. */
            size_t capacity;      /* Allocated child slots. */
        } array;
        struct {
            json_object_entry_t *entries; /* Heap array of object members. */
            size_t count;                 /* Number of populated object members. */
            size_t capacity;              /* Allocated object member slots. */
        } object;
    } as;
};

/* Exported constants --------------------------------------------------------*/
/* Exported macro ------------------------------------------------------------*/
/* Exported functions ------------------------------------------------------- */
/**
 * @brief Read a whole text file into memory.
 * @param[in] path Path to the input file.
 * @param[out] contents Receives a newly allocated, null-terminated buffer.
 * @return 0 on success, -1 on failure.
 */
int json_read_text_file(const char *path, char **contents);

/**
 * @brief Parse a JSON document into a generic value tree.
 * @param[in] text Null-terminated JSON document text.
 * @param[out] out_value Receives the root JSON value on success.
 * @return 0 on success, -1 on failure.
 */
int json_parse_document(const char *text, json_value_t **out_value);

/**
 * @brief Pretty-print a JSON value tree.
 * @param[in] stream Output stream to write to.
 * @param[in] value JSON value to print.
 * @param[in] indent Current indentation width in spaces.
 */
void json_print_value(FILE *stream, const json_value_t *value, int indent);

/**
 * @brief Free a JSON value tree and all owned children.
 * @param[in] value JSON value to destroy. NULL is allowed.
 */
void json_free_value(json_value_t *value);

#ifdef __cplusplus
}
#endif

#endif  // JSON_H
