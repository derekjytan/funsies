package com.stripe.interview;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.google.gson.GsonBuilder;
import okhttp3.*;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
	public static ObjectMapper mapper = new ObjectMapper();
	static {
		 mapper.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
	}
	public static void main(String... args) throws IOException {
		List<MyLog> logs = mapper.readValue(new File("./requestlog-charges.json"), new TypeReference<List<MyLog>>(){});
		List<String> apis = logs.stream().map(log -> log.getRequest().headers.get("Host") + log.getRequest().url).collect(Collectors.toList());

		for(int i = 0 ; i < logs.size(); i++) {
			int status  = callApi(apis.get(i), logs.get(i).request.headers, logs.get(i).request.method, logs.get(i).request.body);
			if ( status == logs.get(i).response.getCode()) {
				System.out.println("Expected");
			} else {
				System.out.println("Expect: " + logs.get(i).response.getCode() + " Actually: " + status );
				System.out.println("Unexpected");
			}
		}
	}


	/**
	 * String post(String url, String json) throws IOException {
	 *   RequestBody body = RequestBody.create(json, JSON);
	 *   Request request = new Request.Builder()
	 *       .url(url)
	 *       .post(body)
	 *       .build();
	 *   try (Response response = client.newCall(request).execute()) {
	 *     return response.body().string();
	 *   }
	 * }

	 */
	private static int  callApi(String path, Map<String, String> headers, String method, String body) throws IOException {

		OkHttpClient client = new OkHttpClient();
		if (method.equalsIgnoreCase("get")) {
			Request.Builder requestBuiler = new Request.Builder()
					.url("https://" + path);

			for (String key : headers.keySet()) {
				requestBuiler.addHeader(key, headers.get(key));
			}


			Call call = client.newCall(requestBuiler.build());
			Response response = call.execute();
//			System.out.println(response.body().string());
			return response.code();
		} else if(method.equalsIgnoreCase("post")) {
			RequestBody b = RequestBody.create(body, MediaType.parse("application/x-www-form-urlencoded"));
			Request.Builder requestBuilder = new Request.Builder()
					.url("https://" + path)
					.post(b);

			for (String key : headers.keySet()) {
				requestBuilder.addHeader(key, headers.get(key));
			}

			try (Response response = client.newCall(requestBuilder.build()).execute()) {
				return response.code();
			}
		}
	 	return -1;
	}

}
