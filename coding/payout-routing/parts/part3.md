# Part 3: Negative payout amounts
All requirements from the previous parts still apply, except how routes with a split configuration measure traffic.

Payout amounts can now be negative, like a reversal that pulls money back from a bank account, or zero. Counting payouts no longer tells you how much money each partner moves. So routes with a split configuration now balance net volume instead of payout counts:

A partner's net volume on a route is the sum of the amounts of the payouts routed to it there. A negative amount reduces it.
For each eligible partner, simulate sending it the payout: add the payout's amount to its net volume.
In that simulation, the route's total is the sum of its partners' net volumes. It's the same whichever partner you simulate, and it can be zero or negative.
A partner's target volume is its target percentage of that total: target / 100 × total. The simulation's deviation is the sum, over the route's configured partners, of |net volume − target volume|.
Pick the eligible partner with the smallest deviation. On a tie, pick the one that comes first in the routing order.
Compare deviations exactly. They are amounts of money and can run into the millions, which is beyond what a fixed floating-point tolerance like 1e-9 can handle. Since amounts and targets are integers, 100 × deviation is always an integer.

For any non-zero total, this ranks the candidates exactly like comparing percentage shares of net volume (100 × net volume / total) with the targets. When the total is 0, though, those shares are undefined, and your router must keep working.

Routes without a split configuration still spread payouts evenly by count, as in Part 1, whatever their amounts.

Function Description
Unchanged: route_payouts(routing_tree, availability, payouts, split_config).

Returns
list: for each payout, in order, the name of the partner it was routed to, or None
Constraints
All constraints from the previous parts still apply, except that amount is now an integer with -10^4 <= amount <= 10^4. It can be negative or zero.

Sample Case 0
Sample Input

routing_tree = {"GB": {"GBP": ["barclays", "hsbc"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_2", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_3", "country": "GB", "currency": "GBP", "amount": 500},
    {"id": "po_4", "country": "GB", "currency": "GBP", "amount": -800},
    {"id": "po_5", "country": "GB", "currency": "GBP", "amount": 2000}
]

split_config = {"GB": {"GBP": {"barclays": 70, "hsbc": 30}}}
Sample Output

["barclays", "hsbc", "barclays", "hsbc", "barclays"]
Explanation

payout	to barclays: volumes, total, target volumes, deviation	to hsbc: volumes, deviation	picked
po_1 (1000)	1000 / 0, total 1000, targets 700 / 300: 300 + 300 = 600	0 / 1000: 700 + 700 = 1400	barclays
po_2 (1000)	2000 / 0, total 2000, targets 1400 / 600: 600 + 600 = 1200	1000 / 1000: 400 + 400 = 800	hsbc
po_3 (500)	1500 / 1000, total 2500, targets 1750 / 750: 250 + 250 = 500	1000 / 1500: 750 + 750 = 1500	barclays
po_4 (-800)	700 / 1000, total 1700, targets 1190 / 510: 490 + 490 = 980	1500 / 200: 310 + 310 = 620	hsbc
po_5 (2000)	3500 / 200, total 3700, targets 2590 / 1110: 910 + 910 = 1820	1500 / 2200: 1090 + 1090 = 2180	barclays
The reversal po_4 goes to hsbc, because hsbc was above its target share.

Sample Case 1
Sample Input

routing_tree = {"GB": {"GBP": ["barclays", "hsbc"]}}

availability = {}

payouts = [
    {"id": "po_1", "country": "GB", "currency": "GBP", "amount": 1000},
    {"id": "po_2", "country": "GB", "currency": "GBP", "amount": 500},
    {"id": "po_3", "country": "GB", "currency": "GBP", "amount": -1500},
    {"id": "po_4", "country": "GB", "currency": "GBP", "amount": 400}
]

split_config = {"GB": {"GBP": {"barclays": 30, "hsbc": 70}}}
Sample Output

["hsbc", "barclays", "hsbc", "hsbc"]
Explanation

payout	to barclays: volumes, total, target volumes, deviation	to hsbc: volumes, deviation	picked
po_1 (1000)	1000 / 0, total 1000, targets 300 / 700: 700 + 700 = 1400	0 / 1000: 300 + 300 = 600	hsbc
po_2 (500)	500 / 1000, total 1500, targets 450 / 1050: 50 + 50 = 100	0 / 1500: 450 + 450 = 900	barclays
po_3 (-1500)	-1000 / 1000, total 0, targets 0 / 0: 1000 + 1000 = 2000	500 / -500: 500 + 500 = 1000	hsbc
po_4 (400)	900 / -500, total 400, targets 120 / 280: 780 + 780 = 1560	500 / -100: 380 + 380 = 760	hsbc
At po_3 the total is 0, so percentage shares would divide by zero. With target volumes, both targets are simply 0, and hsbc is the better pick.
