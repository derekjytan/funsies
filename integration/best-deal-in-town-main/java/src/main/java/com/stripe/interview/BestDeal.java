package com.stripe.interview;

import com.google.gson.Gson;
import com.stripe.interview.response.BuylistResponse;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

public class BestDeal {
    static final String BASE_URL =
        "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/";
    static final String TOKEN = System.getenv().getOrDefault("BEST_DEAL_TOKEN", "");

    public static void main(String[] args) throws Exception {
        // This local example checks that your starter runs. No API request is made.

        Gson gson = new Gson();
        BuylistResponse example = gson.fromJson("""
            {
              "name": "Hamlet Prince of Denmark",
              "set_name": "Tragedies Vol 1",
              "set_code": "TRG1",
              "finish": "NF",
              "listings": [{"condition": "NM", "offer": 2.00, "want": 3}]
            }
            """, BuylistResponse.class);
        if (example.name().equals("Hamlet Prince of Denmark")) {
            System.out.println("Best Deal in Town starter is ready.");
        }
    }
}
