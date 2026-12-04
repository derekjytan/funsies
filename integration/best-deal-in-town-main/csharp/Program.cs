using System.Net.Http;
using System.Text.Json;

class Program
{
    const string BaseUrl =
        "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/";
    static readonly string Token = Environment.GetEnvironmentVariable("BEST_DEAL_TOKEN") ?? "";

    static void Main()
    {
        // This local example checks that your starter runs. No API request is made.
        using JsonDocument example = JsonDocument.Parse(
            "{\"message\": \"Best Deal in Town starter is ready.\"}"
        );
        Console.WriteLine(example.RootElement.GetProperty("message").GetString());

        // Begin your solution here when your interviewer provides the task.
    }
}
