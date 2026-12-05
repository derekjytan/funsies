# Payout Routing (AI-assisted round practice)

Practice kit, not a confirmed Stripe question. Write your code in `solution.py`, then run the tests for the parts you've unlocked:

    python3 run_tests.py 1      # Part 1 only
    python3 run_tests.py 2      # Parts 1 and 2
    python3 run_tests.py 3      # all parts

Only open `parts/part2.md` after Part 1 passes, and `parts/part3.md` after Part 2 passes. Don't let the agent read ahead either. The "Custom testing" and "Input Format" notes below come from the original HackerRank-style kit; here you just call the function.

## Part 1: Route payouts evenly

Stripe pays out merchants' balances to their bank accounts through banking partners. Usually several partners can send money in a given country and currency, so a router decides which partner sends each payout.

Implement route_payouts(routing_tree, availability, payouts):

routing_tree maps each country to its currencies, and each currency to the list of partners that can send payouts in that country and currency, in routing order:

{
    "US": {"USD": ["chase", "wells_fargo"]},
    "GB": {"GBP": ["barclays", "hsbc"], "USD": ["hsbc", "barclays"]}
}
A country and currency pair, such as GB and USD, is a route.

availability maps partners to True (up) or False (down). A partner with no entry is available.

payouts lists the payouts in the order they arrive. Each one is a dict like {"id": "po_1", "country": "US", "currency": "USD", "amount": 2500}, where amount is in the currency's minor unit (cents for USD).

Route the payouts one at a time, in order:

A payout's eligible partners are the available partners listed for its route.
Pick the eligible partner that has been sent the fewest payouts on this route so far. Each route keeps its own counts: payouts a partner sends on one route don't count on another.
If several eligible partners are tied, pick the one that comes first in the route's routing order.
Count the payout against the partner you picked.
A payout whose route isn't in the routing tree, or whose partners are all down, can't be routed. Its result is None and nothing is counted.

Function Description
Complete the function route_payouts in the editor below.

route_payouts has the following parameters:

dict routing_tree: country → currency → list of partner names, in routing order
dict availability: partner name → True / False
dict payouts[n]: the payouts, in arrival order
Returns
list: for each payout, in order, the name of the partner it was routed to, or None
Custom testing prints the result as JSON (null for None), which is how the sample outputs below show it.

Constraints
0 <= n <= 10^4
Countries, currencies and partner names are non-empty strings. A partner appears at most once in a route's list, but it can be listed on several routes, in a different position on each.
Every payout has the keys id, country, currency and amount. In this part, amount is a positive integer.
Input Format For Custom Testing
The first line contains routing_tree as a single-line JSON object.
The second line contains availability as a single-line JSON object.
The third line contains payouts as a single-line JSON array.
Sample Case 0
Sample Input

routing_tree = {"US": {"USD": ["chase", "wells_fargo"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "US", "currency": "USD", "amount": 1000},
    {"id": "po_2", "country": "US", "currency": "USD", "amount": 2500},
    {"id": "po_3", "country": "US", "currency": "USD", "amount": 300},
    {"id": "po_4", "country": "US", "currency": "USD", "amount": 4200}
]
Sample Output

["chase", "wells_fargo", "chase", "wells_fargo"]
Explanation

Both partners start with 0 payouts on the route, so po_1 goes to chase, the first in routing order. Then wells_fargo has fewer, so it gets po_2. The two tie again for po_3, and so on.

Sample Case 1
Sample Input

routing_tree = {"US": {"USD": ["chase", "wells_fargo", "citi"]}}

availability = {"wells_fargo": false, "citi": true}

payouts = [
    {"id": "po_1", "country": "US", "currency": "USD", "amount": 500},
    {"id": "po_2", "country": "US", "currency": "USD", "amount": 700},
    {"id": "po_3", "country": "US", "currency": "USD", "amount": 900}
]
Sample Output

["chase", "citi", "chase"]
Explanation

wells_fargo is down, so only chase and citi are eligible. They take turns, starting with chase.

Sample Case 2
Sample Input

routing_tree = {"GB": {"GBP": ["barclays", "hsbc"], "USD": ["hsbc", "barclays"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "GB", "currency": "GBP", "amount": 100},
    {"id": "po_2", "country": "GB", "currency": "USD", "amount": 100},
    {"id": "po_3", "country": "GB", "currency": "GBP", "amount": 100},
    {"id": "po_4", "country": "GB", "currency": "USD", "amount": 100},
    {"id": "po_5", "country": "FR", "currency": "EUR", "amount": 100},
    {"id": "po_6", "country": "GB", "currency": "EUR", "amount": 100}
]
Sample Output

["barclays", "hsbc", "hsbc", "barclays", null, null]
Explanation

GB/GBP and GB/USD are separate routes with separate counts.
po_1 is the first GBP payout, so it goes to barclays, the first in GBP's order.
po_2 is the first USD payout, so it goes to hsbc, the first in USD's order. barclays's GBP payout doesn't matter here.
po_3 and po_4 go to whichever partner has fewer payouts on their own route.
po_5 and po_6 have no route in the tree, so they return None.
