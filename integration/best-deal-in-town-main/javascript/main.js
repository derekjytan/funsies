const BASE_URL =
  "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/";
const TOKEN = process.env.BEST_DEAL_TOKEN ?? "";

async function main() {
  // This local example checks that your starter runs. No API request is made.
  const example = JSON.parse('{"message": "Best Deal in Town starter is ready."}');
  console.log(example.message);

  // Begin your solution here when your interviewer provides the task.
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
