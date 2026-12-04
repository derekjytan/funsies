package com.stripe.interview

import java.net.URI
import java.net.http.{HttpClient, HttpRequest, HttpResponse}

object BestDeal {
  val BaseUrl = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
  val Token = sys.env.getOrElse("BEST_DEAL_TOKEN", "")

  def main(args: Array[String]): Unit = {
    // This local example checks that your starter runs. No API request is made.
    val example = ujson.read("""{"message": "Best Deal in Town starter is ready."}""")
    println(example("message").str)

    // Begin your solution here when your interviewer provides the task.
  }
}
