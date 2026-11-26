/*
 * Copyright © 2026 Stripe, LLC. All rights reserved.
 * PROPRIETARY AND CONFIDENTIAL.
 */

/* Includes ------------------------------------------------------------------*/
#include "json/json.h"
#include "cpr/cpr.h"

#include <stdio.h>
#include <stdlib.h>

/* Private define ------------------------------------------------------------*/
/* Private typedef -----------------------------------------------------------*/
/* Private variables ---------------------------------------------------------*/
/* Private function ----------------------------------------------------------*/
/* Public function -----------------------------------------------------------*/
int main(void) {
    const char *json_path = "demo.json";
    char *json_text = NULL;
    json_value_t *root = NULL;
    cpr_response_t response;
    int exit_code = EXIT_FAILURE;

    if (json_read_text_file(json_path, &json_text) != 0) {
        fprintf(stderr, "Failed to read JSON fixture: %s\n", json_path);
        return EXIT_FAILURE;
    }

    if (json_parse_document(json_text, &root) != 0) {
        fprintf(stderr, "Failed to parse JSON document.\n");
        goto cleanup;
    }

    printf("Parsed JSON:\n");
    json_print_value(stdout, root, 0);
    printf("\n\n");

    if (cpr_init() != 0) {
        fprintf(stderr, "Failed to initialize curl.\n");
        goto cleanup;
    }

    if (cpr_get_url("https://stripe.com/", &response) != 0) {
        fprintf(stderr, "Failed to GET https://stripe.com/.\n");
        cpr_shutdown();
        goto cleanup;
    }

    printf("GET https://stripe.com/ -> HTTP %ld\n", response.status_code);
    cpr_free_response(&response);
    cpr_shutdown();

    exit_code = EXIT_SUCCESS;

cleanup:
    free(json_text);
    json_free_value(root);
    return exit_code;
}
