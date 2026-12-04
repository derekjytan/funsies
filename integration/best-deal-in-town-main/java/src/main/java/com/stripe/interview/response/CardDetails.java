package com.stripe.interview.response;

import com.google.gson.annotations.SerializedName;

public record CardDetails(
    String id,
    String name,
    @SerializedName("collector_number") String collectorNumber,
    String finish,
    @SerializedName("set_name") String setName,
    @SerializedName("set_code") String setCode
) {}
