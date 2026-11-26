/*
 * Copyright © 2026 Stripe, LLC. All rights reserved.
 * PROPRIETARY AND CONFIDENTIAL.
 */

/* Includes ------------------------------------------------------------------*/
#include "json.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Private define ------------------------------------------------------------*/
/* Private typedef -----------------------------------------------------------*/
/* Private variables ---------------------------------------------------------*/
/* Private function ----------------------------------------------------------*/
/**
 * @brief Duplicate a substring into a newly allocated C string.
 * @param[in] text Source character range start.
 * @param[in] length Number of bytes to copy.
 * @return Newly allocated string on success, NULL on failure.
 */
static char *json_duplicate_text(const char *text, size_t length);

/**
 * @brief Advance a cursor past ASCII whitespace.
 * @param[in,out] cursor Cursor to update in place.
 */
static void json_skip_whitespace(const char **cursor);

/**
 * @brief Allocate a new JSON node of the requested type.
 * @param[in] type JSON value type to assign.
 * @return Newly allocated node on success, NULL on failure.
 */
static json_value_t *json_new_value(json_type_t type);

/**
 * @brief Free a partially constructed object entry array.
 * @param[in] entries Object entries to destroy.
 * @param[in] count Number of valid entries.
 */
static void json_destroy_partial_object(json_object_entry_t *entries, size_t count);

/**
 * @brief Append one child item to a JSON array node.
 * @param[in,out] array_value Array node receiving the child.
 * @param[in] item Child node to append.
 * @return 0 on success, -1 on failure.
 */
static int json_array_append(json_value_t *array_value, json_value_t *item);

/**
 * @brief Append one key/value pair to a JSON object node.
 * @param[in,out] object_value Object node receiving the entry.
 * @param[in] key Heap-allocated key string transferred into the object.
 * @param[in] item Child node transferred into the object.
 * @return 0 on success, -1 on failure.
 */
static int json_object_append(json_value_t *object_value, char *key, json_value_t *item);

/**
 * @brief Parse one JSON string token.
 * @param[in,out] cursor Cursor positioned at the opening quote.
 * @param[out] out_string Receives a newly allocated decoded string.
 * @return 0 on success, -1 on failure.
 */
static int json_parse_string_raw(const char **cursor, char **out_string);

/**
 * @brief Match and consume a fixed JSON literal.
 * @param[in,out] cursor Cursor positioned at the literal start.
 * @param[in] literal Expected literal text.
 * @return 0 on success, -1 on mismatch.
 */
static int json_parse_literal(const char **cursor, const char *literal);

/**
 * @brief Parse one JSON number token.
 * @param[in,out] cursor Cursor positioned at the number start.
 * @param[out] out_value Receives the parsed numeric node.
 * @return 0 on success, -1 on failure.
 */
static int json_parse_number(const char **cursor, json_value_t **out_value);

/**
 * @brief Parse one JSON array.
 * @param[in,out] cursor Cursor positioned at '['.
 * @param[out] out_value Receives the parsed array node.
 * @return 0 on success, -1 on failure.
 */
static int json_parse_array(const char **cursor, json_value_t **out_value);

/**
 * @brief Parse one JSON object.
 * @param[in,out] cursor Cursor positioned at '{'.
 * @param[out] out_value Receives the parsed object node.
 * @return 0 on success, -1 on failure.
 */
static int json_parse_object(const char **cursor, json_value_t **out_value);

/**
 * @brief Parse any JSON value from the current cursor location.
 * @param[in,out] cursor Cursor positioned at the next value.
 * @param[out] out_value Receives the parsed node.
 * @return 0 on success, -1 on failure.
 */
static int json_parse_value(const char **cursor, json_value_t **out_value);

/**
 * @brief Print indentation spaces.
 * @param[in] stream Output stream to write to.
 * @param[in] indent Number of spaces to emit.
 */
static void json_print_indent(FILE *stream, int indent);

/**
 * @brief Print a JSON string with escaping.
 * @param[in] stream Output stream to write to.
 * @param[in] text String to emit.
 */
static void json_print_string(FILE *stream, const char *text);

/* Public function -----------------------------------------------------------*/
/**
 * @brief Read a whole text file into memory.
 * @param[in] path Path to the input file.
 * @param[out] contents Receives a newly allocated, null-terminated buffer.
 * @return 0 on success, -1 on failure.
 */
int json_read_text_file(const char *path, char **contents) {
    FILE *input = NULL;
    long file_size;
    size_t bytes_read;
    char *buffer = NULL;

    input = fopen(path, "rb");
    if (input == NULL) {
        return -1;
    }

    if (fseek(input, 0L, SEEK_END) != 0) {
        fclose(input);
        return -1;
    }

    file_size = ftell(input);
    if (file_size < 0L) {
        fclose(input);
        return -1;
    }

    if (fseek(input, 0L, SEEK_SET) != 0) {
        fclose(input);
        return -1;
    }

    buffer = (char *)malloc((size_t)file_size + 1U);
    if (buffer == NULL) {
        fclose(input);
        return -1;
    }

    bytes_read = fread(buffer, 1U, (size_t)file_size, input);
    fclose(input);

    if (bytes_read != (size_t)file_size) {
        free(buffer);
        return -1;
    }

    buffer[bytes_read] = '\0';
    *contents = buffer;
    return 0;
}

static char *json_duplicate_text(const char *text, size_t length) {
    char *copy = (char *)malloc(length + 1U);
    if (copy == NULL) {
        return NULL;
    }

    memcpy(copy, text, length);
    copy[length] = '\0';
    return copy;
}

static void json_skip_whitespace(const char **cursor) {
    while (**cursor != '\0' && isspace((unsigned char)**cursor)) {
        (*cursor)++;
    }
}

static json_value_t *json_new_value(json_type_t type) {
    json_value_t *value = (json_value_t *)calloc(1U, sizeof(json_value_t));
    if (value == NULL) {
        return NULL;
    }

    value->type = type;
    return value;
}

static void json_destroy_partial_object(json_object_entry_t *entries, size_t count) {
    size_t index;

    for (index = 0U; index < count; ++index) {
        free(entries[index].key);
        json_free_value(entries[index].value);
    }

    free(entries);
}

static int json_array_append(json_value_t *array_value, json_value_t *item) {
    json_value_t **next_items;
    size_t next_capacity = array_value->as.array.capacity == 0U ? 8U : array_value->as.array.capacity;

    if (array_value->as.array.count == array_value->as.array.capacity) {
        while (next_capacity <= array_value->as.array.count) {
            next_capacity *= 2U;
        }

        next_items = (json_value_t **)realloc(array_value->as.array.items, next_capacity * sizeof(json_value_t *));
        if (next_items == NULL) {
            return -1;
        }

        array_value->as.array.items = next_items;
        array_value->as.array.capacity = next_capacity;
    }

    array_value->as.array.items[array_value->as.array.count++] = item;
    return 0;
}

static int json_object_append(json_value_t *object_value, char *key, json_value_t *item) {
    json_object_entry_t *next_entries;
    size_t next_capacity = object_value->as.object.capacity == 0U ? 8U : object_value->as.object.capacity;

    if (object_value->as.object.count == object_value->as.object.capacity) {
        while (next_capacity <= object_value->as.object.count) {
            next_capacity *= 2U;
        }

        next_entries =
            (json_object_entry_t *)realloc(object_value->as.object.entries, next_capacity * sizeof(json_object_entry_t));
        if (next_entries == NULL) {
            return -1;
        }

        object_value->as.object.entries = next_entries;
        object_value->as.object.capacity = next_capacity;
    }

    object_value->as.object.entries[object_value->as.object.count].key = key;
    object_value->as.object.entries[object_value->as.object.count].value = item;
    object_value->as.object.count++;
    return 0;
}

static int json_parse_string_raw(const char **cursor, char **out_string) {
    const char *start;
    char *buffer;
    size_t length = 0U;

    if (**cursor != '"') {
        return -1;
    }

    (*cursor)++;
    start = *cursor;

    while (**cursor != '\0' && **cursor != '"') {
        if (**cursor == '\\') {
            (*cursor)++;
            if (**cursor == '\0') {
                return -1;
            }
        }
        (*cursor)++;
    }

    if (**cursor != '"') {
        return -1;
    }

    buffer = (char *)malloc((size_t)(*cursor - start) + 1U);
    if (buffer == NULL) {
        return -1;
    }

    *cursor = start;
    while (**cursor != '\0' && **cursor != '"') {
        char current = **cursor;

        if (current == '\\') {
            (*cursor)++;
            current = **cursor;
            if (current == 'n') {
                current = '\n';
            } else if (current == 'r') {
                current = '\r';
            } else if (current == 't') {
                current = '\t';
            }
        }

        buffer[length++] = current;
        (*cursor)++;
    }

    if (**cursor != '"') {
        free(buffer);
        return -1;
    }

    buffer[length] = '\0';
    (*cursor)++;
    *out_string = buffer;
    return 0;
}

static int json_parse_literal(const char **cursor, const char *literal) {
    size_t length = strlen(literal);

    if (strncmp(*cursor, literal, length) != 0) {
        return -1;
    }

    *cursor += length;
    return 0;
}

static int json_parse_number(const char **cursor, json_value_t **out_value) {
    char *end = NULL;
    json_value_t *value = json_new_value(JSON_TYPE_NUMBER);

    if (value == NULL) {
        return -1;
    }

    value->as.number = strtod(*cursor, &end);
    if (end == *cursor) {
        json_free_value(value);
        return -1;
    }

    *cursor = end;
    *out_value = value;
    return 0;
}

static int json_parse_array(const char **cursor, json_value_t **out_value) {
    json_value_t *value = json_new_value(JSON_TYPE_ARRAY);

    if (value == NULL) {
        return -1;
    }

    (*cursor)++;
    json_skip_whitespace(cursor);

    if (**cursor == ']') {
        (*cursor)++;
        *out_value = value;
        return 0;
    }

    while (**cursor != '\0') {
        json_value_t *item = NULL;

        if (json_parse_value(cursor, &item) != 0) {
            json_free_value(value);
            return -1;
        }

        if (json_array_append(value, item) != 0) {
            json_free_value(item);
            json_free_value(value);
            return -1;
        }

        json_skip_whitespace(cursor);
        if (**cursor == ',') {
            (*cursor)++;
            json_skip_whitespace(cursor);
            continue;
        }

        if (**cursor == ']') {
            (*cursor)++;
            *out_value = value;
            return 0;
        }

        break;
    }

    json_free_value(value);
    return -1;
}

static int json_parse_object(const char **cursor, json_value_t **out_value) {
    json_value_t *value = json_new_value(JSON_TYPE_OBJECT);

    if (value == NULL) {
        return -1;
    }

    (*cursor)++;
    json_skip_whitespace(cursor);

    if (**cursor == '}') {
        (*cursor)++;
        *out_value = value;
        return 0;
    }

    while (**cursor != '\0') {
        char *key = NULL;
        json_value_t *item = NULL;

        if (json_parse_string_raw(cursor, &key) != 0) {
            json_free_value(value);
            return -1;
        }

        json_skip_whitespace(cursor);
        if (**cursor != ':') {
            free(key);
            json_free_value(value);
            return -1;
        }

        (*cursor)++;
        json_skip_whitespace(cursor);

        if (json_parse_value(cursor, &item) != 0) {
            free(key);
            json_free_value(value);
            return -1;
        }

        if (json_object_append(value, key, item) != 0) {
            free(key);
            json_free_value(item);
            json_free_value(value);
            return -1;
        }

        json_skip_whitespace(cursor);
        if (**cursor == ',') {
            (*cursor)++;
            json_skip_whitespace(cursor);
            continue;
        }

        if (**cursor == '}') {
            (*cursor)++;
            *out_value = value;
            return 0;
        }

        break;
    }

    json_free_value(value);
    return -1;
}

static int json_parse_value(const char **cursor, json_value_t **out_value) {
    json_skip_whitespace(cursor);

    if (**cursor == '"') {
        json_value_t *value = json_new_value(JSON_TYPE_STRING);
        if (value == NULL) {
            return -1;
        }

        if (json_parse_string_raw(cursor, &value->as.string) != 0) {
            json_free_value(value);
            return -1;
        }

        *out_value = value;
        return 0;
    }

    if (**cursor == '{') {
        return json_parse_object(cursor, out_value);
    }

    if (**cursor == '[') {
        return json_parse_array(cursor, out_value);
    }

    if (**cursor == '-' || isdigit((unsigned char)**cursor)) {
        return json_parse_number(cursor, out_value);
    }

    if (strncmp(*cursor, "true", 4) == 0) {
        json_value_t *value = json_new_value(JSON_TYPE_BOOL);
        if (value == NULL) {
            return -1;
        }

        if (json_parse_literal(cursor, "true") != 0) {
            json_free_value(value);
            return -1;
        }

        value->as.boolean = 1;
        *out_value = value;
        return 0;
    }

    if (strncmp(*cursor, "false", 5) == 0) {
        json_value_t *value = json_new_value(JSON_TYPE_BOOL);
        if (value == NULL) {
            return -1;
        }

        if (json_parse_literal(cursor, "false") != 0) {
            json_free_value(value);
            return -1;
        }

        value->as.boolean = 0;
        *out_value = value;
        return 0;
    }

    if (strncmp(*cursor, "null", 4) == 0) {
        json_value_t *value = json_new_value(JSON_TYPE_NULL);
        if (value == NULL) {
            return -1;
        }

        if (json_parse_literal(cursor, "null") != 0) {
            json_free_value(value);
            return -1;
        }

        *out_value = value;
        return 0;
    }

    return -1;
}

/**
 * @brief Parse a full JSON document into a value tree.
 * @param[in] text Null-terminated JSON document text.
 * @param[out] out_value Receives the parsed root node.
 * @return 0 on success, -1 on failure.
 */
int json_parse_document(const char *text, json_value_t **out_value) {
    const char *cursor = text;

    if (text == NULL || out_value == NULL) {
        return -1;
    }

    *out_value = NULL;

    if (json_parse_value(&cursor, out_value) != 0) {
        return -1;
    }

    json_skip_whitespace(&cursor);
    if (*cursor != '\0') {
        json_free_value(*out_value);
        *out_value = NULL;
        return -1;
    }

    return 0;
}

static void json_print_indent(FILE *stream, int indent) {
    int index;
    for (index = 0; index < indent; ++index) {
        fputc(' ', stream);
    }
}

static void json_print_string(FILE *stream, const char *text) {
    const char *cursor = text;

    fputc('"', stream);
    while (*cursor != '\0') {
        switch (*cursor) {
        case '"':
            fputs("\\\"", stream);
            break;
        case '\\':
            fputs("\\\\", stream);
            break;
        case '\n':
            fputs("\\n", stream);
            break;
        case '\r':
            fputs("\\r", stream);
            break;
        case '\t':
            fputs("\\t", stream);
            break;
        default:
            fputc(*cursor, stream);
            break;
        }
        cursor++;
    }
    fputc('"', stream);
}

/**
 * @brief Pretty-print a JSON value tree.
 * @param[in] stream Output stream to write to.
 * @param[in] value JSON node to print.
 * @param[in] indent Current indentation width in spaces.
 */
void json_print_value(FILE *stream, const json_value_t *value, int indent) {
    size_t index;

    switch (value->type) {
    case JSON_TYPE_NULL:
        fputs("null", stream);
        break;
    case JSON_TYPE_BOOL:
        fputs(value->as.boolean ? "true" : "false", stream);
        break;
    case JSON_TYPE_NUMBER:
        fprintf(stream, "%.15g", value->as.number);
        break;
    case JSON_TYPE_STRING:
        json_print_string(stream, value->as.string);
        break;
    case JSON_TYPE_ARRAY:
        fputs("[\n", stream);
        for (index = 0U; index < value->as.array.count; ++index) {
            json_print_indent(stream, indent + 2);
            json_print_value(stream, value->as.array.items[index], indent + 2);
            if (index + 1U < value->as.array.count) {
                fputc(',', stream);
            }
            fputc('\n', stream);
        }
        json_print_indent(stream, indent);
        fputc(']', stream);
        break;
    case JSON_TYPE_OBJECT:
        fputs("{\n", stream);
        for (index = 0U; index < value->as.object.count; ++index) {
            json_print_indent(stream, indent + 2);
            json_print_string(stream, value->as.object.entries[index].key);
            fputs(": ", stream);
            json_print_value(stream, value->as.object.entries[index].value, indent + 2);
            if (index + 1U < value->as.object.count) {
                fputc(',', stream);
            }
            fputc('\n', stream);
        }
        json_print_indent(stream, indent);
        fputc('}', stream);
        break;
    }
}

/**
 * @brief Free a JSON value tree and all owned children.
 * @param[in] value Root node to destroy. NULL is allowed.
 */
void json_free_value(json_value_t *value) {
    size_t index;

    if (value == NULL) {
        return;
    }

    switch (value->type) {
    case JSON_TYPE_STRING:
        free(value->as.string);
        break;
    case JSON_TYPE_ARRAY:
        for (index = 0U; index < value->as.array.count; ++index) {
            json_free_value(value->as.array.items[index]);
        }
        free(value->as.array.items);
        break;
    case JSON_TYPE_OBJECT:
        json_destroy_partial_object(value->as.object.entries, value->as.object.count);
        break;
    default:
        break;
    }

    free(value);
}
