require "json"
require "net/http"
require "uri"

BASE_URL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"
TOKEN = ENV.fetch("BEST_DEAL_TOKEN", "")

def main
  # This local example checks that your starter runs. No API request is made.
  example = JSON.parse('{"message": "Best Deal in Town starter is ready."}')
  puts example["message"]

  # Begin your solution here when your interviewer provides the task.
end

main
