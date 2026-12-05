# Part 2: Weighted traffic splitting
All requirements from the previous part still apply.

Sending every partner the same number of payouts isn't always what we want. Some routes now have a split configuration: a target percentage for each of the route's partners. For example, 70% of GB/GBP payouts should go to barclays and 30% to hsbc.

route_payouts takes a fourth argument, split_config, shaped like the routing tree:

split_config = {
    "GB": {"GBP": {"barclays": 70, "hsbc": 30}}
}
Routes without an entry in split_config are routed exactly as in Part 1. For a route with a split configuration, choose among the eligible partners like this:

For each eligible partner, simulate sending it the payout: add 1 to its payout count on this route.
In that simulation, each of the route's partners has an actual share of the route's payouts, in percent: 100 × count / total, where total is the number of payouts routed on this route so far, including this one.
The simulation's deviation is the sum, over all partners in the route's split configuration, of |actual share − target percentage|.
Pick the eligible partner whose simulation has the smallest deviation. On a tie, pick the one that comes first in the routing order.
Shares are fractions, so floating-point rounding can make two equal deviations look slightly different. Treat deviations that differ by less than 1e-9 as equal, or compute them exactly.

A partner that is down keeps its target. Don't spread its percentage over the other partners; it just can't be picked.

Function Description
Complete the function route_payouts in the editor below. It now has the following parameters:

dict routing_tree, dict availability, dict payouts[n]: unchanged
dict split_config: country → currency → {partner name: target percentage}
Returns
list: for each payout, in order, the name of the partner it was routed to, or None
Constraints
All constraints from Part 1 still apply, plus:

For every route in split_config, the routing tree lists the same route, and the configured partners are exactly the partners listed for it. Targets are non-negative integers that add up to 100.
split_config may be empty.
Input Format For Custom Testing
As in Part 1, plus a fourth line with split_config as a single-line JSON object.

Sample Case 0
Sample Input

routing_tree = {"GB": {"GBP": ["barclays", "hsbc"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_2", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_3", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_4", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_5", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_6", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_7", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_8", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_9", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_10", "country": "GB", "currency": "GBP", "amount": 1000}
]

split_config = {"GB": {"GBP": {"barclays": 70, "hsbc": 30}}}
Sample Output

["barclays", "hsbc", "barclays", "barclays", "barclays", "hsbc", "barclays", "barclays", "hsbc", "barclays"]
Explanation

po_1:

to barclays, the shares are 100% / 0% and the deviation is |100 − 70| + |0 − 30| = 60;
to hsbc, the shares are 0% / 100% and the deviation is 70 + 70 = 140.
So barclays gets it.

po_2:

to barclays, the shares stay 100% / 0% (deviation 60);
to hsbc, they become 50% / 50%, a deviation of 20 + 20 = 40.
So hsbc gets it.

po_5: barclays has 3 payouts and hsbc has 1.

to barclays, the shares are 80% / 20% (deviation 10 + 10 = 20);
to hsbc, they are 60% / 40% (also 20).
It's a tie, so barclays gets it because it comes first.

After ten payouts, barclays has 7 and hsbc has 3: exactly 70/30.

Sample Case 1
Sample Input

routing_tree = {"GB": {"GBP": ["barclays", "hsbc"]}, "US": {"USD": ["chase", "wells_fargo"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "US", "currency": "USD", "amount": 50},
    {"id": "po_2", "country": "GB", "currency": "GBP", "amount": 50},
    {"id": "po_3", "country": "US", "currency": "USD", "amount": 50},
    {"id": "po_4", "country": "GB", "currency": "GBP", "amount": 50},
    {"id": "po_5", "country": "US", "currency": "USD", "amount": 50},
    {"id": "po_6", "country": "GB", "currency": "GBP", "amount": 50}
]

split_config = {"GB": {"GBP": {"barclays": 80, "hsbc": 20}}}
Sample Output

["chase", "barclays", "wells_fargo", "barclays", "chase", "hsbc"]
Explanation

US/USD has no split configuration, so its payouts still take turns, as in Part 1.

For GB/GBP:

po_2 and po_4 go to barclays. For po_4, barclays gives 100% / 0% (deviation 40), while hsbc gives 50% / 50% (deviation 60).
For po_6, barclays would give 100% / 0% (deviation 40) and hsbc gives 66.7% / 33.3% (deviation 26.7). So hsbc gets it.
