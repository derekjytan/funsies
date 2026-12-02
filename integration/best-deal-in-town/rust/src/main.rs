use std::env;

const BASE_URL: &str = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/";

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let token = env::var("BEST_DEAL_TOKEN").unwrap_or_default();

    // This local example checks that your starter runs. No API request is made.
    let example: serde_json::Value =
        serde_json::from_str(r#"{"message": "Best Deal in Town starter is ready."}"#)?;
    println!("{}", example["message"].as_str().unwrap());

    // Begin your solution here when your interviewer provides the task.
    // reqwest::blocking::Client is available for HTTP requests.
    // The base URL and token are intentionally unused until you start the task.
    let _ = (BASE_URL, &token);
    Ok(())
}
