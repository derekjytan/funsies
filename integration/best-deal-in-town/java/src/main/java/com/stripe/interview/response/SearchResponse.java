package com.stripe.interview.response;

import com.google.gson.annotations.SerializedName;
import java.util.List;

public record SearchResponse(
    String name,
    @SerializedName("set_name") String setName,
    @SerializedName("set_code") String setCode,
    String finish,
    List<SaleListing> listings,
    @SerializedName("relevance_score") Double relevanceScore
) {}
