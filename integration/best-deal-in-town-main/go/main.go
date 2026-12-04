package main

import (
	"encoding/json"
	"fmt"
	"log"
	"os"
)

const baseURL = "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/"

var token = os.Getenv("BEST_DEAL_TOKEN")

func main() {
	// This local example checks that your starter runs. No API request is made.
	var example map[string]any
	if err := json.Unmarshal([]byte(`{"message": "Best Deal in Town starter is ready."}`), &example); err != nil {
		log.Fatal(err)
	}
	fmt.Println(example["message"])

	// Begin your solution here when your interviewer provides the task.
	// Add net/http to the imports when you start making requests.
}
