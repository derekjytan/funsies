package com.stripe.interview.response;

import com.google.gson.annotations.SerializedName;
import java.util.List;

public record BuylistResponse(
    String name,
    @SerializedName("set_name") String setName,
    @SerializedName("set_code") String setCode,
    String finish,
    List<BuylistListing> listings,
    @SerializedName("relevance_score") Double relevanceScore
) {}
