"""Usage: python3 run_tests.py N   (runs Parts 1..N, default 1)

Don't read this file ahead of time; the test inputs give away later parts.
"""
import random
import sys

from solution import route_payouts

CASES = {1: [('sample 0: two partners take turns', {'US': {'USD': ['chase', 'wells_fargo']}}, {},
      [{'amount': 1000, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 2500, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 300, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 4200, 'country': 'US', 'currency': 'USD', 'id': 'po_4'}],
      None, ['chase', 'wells_fargo', 'chase', 'wells_fargo']),
     ('sample 1: down partner skipped', {'US': {'USD': ['chase', 'wells_fargo', 'citi']}}, {'citi': True, 'wells_fargo': False},
      [{'amount': 500, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 700, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 900, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}],
      None, ['chase', 'citi', 'chase']),
     ('sample 2: separate routes, unknown routes', {'GB': {'GBP': ['barclays', 'hsbc'], 'USD': ['hsbc', 'barclays']}}, {},
      [{'amount': 100, 'country': 'GB', 'currency': 'GBP', 'id': 'po_1'}, {'amount': 100, 'country': 'GB', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 100, 'country': 'GB', 'currency': 'GBP', 'id': 'po_3'}, {'amount': 100, 'country': 'GB', 'currency': 'USD', 'id': 'po_4'},
       {'amount': 100, 'country': 'FR', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 100, 'country': 'GB', 'currency': 'EUR', 'id': 'po_6'}],
      None, ['barclays', 'hsbc', 'hsbc', 'barclays', None, None]),
     ('no payouts', {'US': {'USD': ['chase']}}, {}, [], None, []),
     ('ties go by routing order, not name', {'US': {'USD': ['zeta', 'alpha', 'mid']}}, {},
      [{'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_4'},
       {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_5'}],
      None, ['zeta', 'alpha', 'mid', 'zeta', 'alpha']),
     ('all partners down gives None', {'US': {'USD': ['chase', 'citi']}}, {'chase': False, 'citi': False},
      [{'amount': 10, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 20, 'country': 'US', 'currency': 'USD', 'id': 'po_2'}], None, [None, None]),
     ('unroutable payouts count for nothing', {'CA': {'CAD': ['rbc']}, 'US': {'USD': ['chase', 'citi']}}, {'rbc': False},
      [{'amount': 5, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 5, 'country': 'CA', 'currency': 'CAD', 'id': 'po_2'},
       {'amount': 5, 'country': 'FR', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 5, 'country': 'US', 'currency': 'USD', 'id': 'po_4'},
       {'amount': 5, 'country': 'US', 'currency': 'USD', 'id': 'po_5'}],
      None, ['chase', None, None, 'citi', 'chase']),
     ('availability is global across routes', {'GB': {'USD': ['citi', 'chase']}, 'US': {'USD': ['chase', 'citi']}}, {'citi': False},
      [{'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 1, 'country': 'GB', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 1, 'country': 'GB', 'currency': 'USD', 'id': 'po_4'}],
      None, ['chase', 'chase', 'chase', 'chase']),
     ('single-partner route', {'JP': {'JPY': ['mufg']}}, {},
      [{'amount': 100, 'country': 'JP', 'currency': 'JPY', 'id': 'po_1'}, {'amount': 200, 'country': 'JP', 'currency': 'JPY', 'id': 'po_2'},
       {'amount': 300, 'country': 'JP', 'currency': 'JPY', 'id': 'po_3'}],
      None, ['mufg', 'mufg', 'mufg']),
     ('partner on several routes keeps separate counts', {'US': {'EUR': ['b', 'a'], 'USD': ['a', 'b']}}, {},
      [{'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 1, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 1, 'country': 'US', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 1, 'country': 'US', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 1, 'country': 'US', 'currency': 'EUR', 'id': 'po_6'}],
      None, ['a', 'b', 'a', 'b', 'a', 'b'])],
 2: [('sample 0: 70/30 split', {'GB': {'GBP': ['barclays', 'hsbc']}}, {},
      [{'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_1'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_2'},
       {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_3'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_4'},
       {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_5'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_6'},
       {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_7'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_8'},
       {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_9'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_10'}],
      {'GB': {'GBP': {'barclays': 70, 'hsbc': 30}}}, ['barclays', 'hsbc', 'barclays', 'barclays', 'barclays', 'hsbc', 'barclays', 'barclays', 'hsbc', 'barclays']),
     ('sample 1: unsplit route still takes turns', {'GB': {'GBP': ['barclays', 'hsbc']}, 'US': {'USD': ['chase', 'wells_fargo']}}, {},
      [{'amount': 50, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 50, 'country': 'GB', 'currency': 'GBP', 'id': 'po_2'},
       {'amount': 50, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 50, 'country': 'GB', 'currency': 'GBP', 'id': 'po_4'},
       {'amount': 50, 'country': 'US', 'currency': 'USD', 'id': 'po_5'}, {'amount': 50, 'country': 'GB', 'currency': 'GBP', 'id': 'po_6'}],
      {'GB': {'GBP': {'barclays': 80, 'hsbc': 20}}}, ['chase', 'barclays', 'wells_fargo', 'barclays', 'chase', 'hsbc']),
     ('empty split_config behaves like Part 1', {'US': {'USD': ['chase', 'citi']}}, {},
      [{'amount': 10, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': 10, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 10, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 10, 'country': 'US', 'currency': 'USD', 'id': 'po_4'}],
      {}, ['chase', 'citi', 'chase', 'citi']),
     ('60/30/10 over 10 payouts', {'X': {'EUR': ['a', 'b', 'c']}}, {},
      [{'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_6'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_7'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_8'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_9'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_10'}],
      {'X': {'EUR': {'a': 60, 'b': 30, 'c': 10}}}, ['a', 'b', 'a', 'a', 'b', 'a', 'c', 'a', 'b', 'a']),
     ('20/30/50 over 20 payouts', {'X': {'EUR': ['a', 'b', 'c']}}, {},
      [{'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_6'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_7'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_8'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_9'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_10'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_11'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_12'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_13'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_14'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_15'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_16'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_17'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_18'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_19'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_20'}],
      {'X': {'EUR': {'a': 20, 'b': 30, 'c': 50}}}, ['c', 'b', 'a', 'c', 'b', 'c', 'c', 'a', 'b', 'c', 'c', 'b', 'a', 'c', 'b', 'c', 'c', 'a', 'b', 'c']),
     ('down partner keeps its target', {'X': {'EUR': ['a', 'b', 'c']}}, {'c': False},
      [{'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_6'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_7'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_8'}],
      {'X': {'EUR': {'a': 50, 'b': 30, 'c': 20}}}, ['a', 'b', 'a', 'b', 'a', 'a', 'b', 'a']),
     ('zero-percent partner', {'X': {'EUR': ['a', 'b']}}, {},
      [{'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'}],
      {'X': {'EUR': {'a': 0, 'b': 100}}}, ['b', 'b', 'b', 'b']),
     ('split route with every partner down', {'X': {'EUR': ['a', 'b']}}, {'a': False, 'b': False},
      [{'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'}], {'X': {'EUR': {'a': 50, 'b': 50}}}, [None, None]),
     ('split and unsplit routes share a partner', {'X': {'EUR': ['a', 'b'], 'USD': ['b', 'a']}}, {},
      [{'amount': 7, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 7, 'country': 'X', 'currency': 'USD', 'id': 'po_2'}, {'amount': 7, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'},
       {'amount': 7, 'country': 'X', 'currency': 'USD', 'id': 'po_4'}, {'amount': 7, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 7, 'country': 'X', 'currency': 'EUR', 'id': 'po_6'}],
      {'X': {'EUR': {'a': 25, 'b': 75}}}, ['b', 'b', 'a', 'a', 'b', 'b'])],
 3: [('sample 0: reversal goes to the over-target partner', {'GB': {'GBP': ['barclays', 'hsbc']}}, {},
      [{'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_1'}, {'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_2'},
       {'amount': 500, 'country': 'GB', 'currency': 'GBP', 'id': 'po_3'}, {'amount': -800, 'country': 'GB', 'currency': 'GBP', 'id': 'po_4'},
       {'amount': 2000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_5'}],
      {'GB': {'GBP': {'barclays': 70, 'hsbc': 30}}}, ['barclays', 'hsbc', 'barclays', 'hsbc', 'barclays']),
     ('sample 1: total of zero', {'GB': {'GBP': ['barclays', 'hsbc']}}, {},
      [{'amount': 1000, 'country': 'GB', 'currency': 'GBP', 'id': 'po_1'}, {'amount': 500, 'country': 'GB', 'currency': 'GBP', 'id': 'po_2'},
       {'amount': -1500, 'country': 'GB', 'currency': 'GBP', 'id': 'po_3'}, {'amount': 400, 'country': 'GB', 'currency': 'GBP', 'id': 'po_4'}],
      {'GB': {'GBP': {'barclays': 30, 'hsbc': 70}}}, ['hsbc', 'barclays', 'hsbc', 'hsbc']),
     ('unsplit route ignores amounts', {'US': {'USD': ['chase', 'citi']}}, {},
      [{'amount': 10000, 'country': 'US', 'currency': 'USD', 'id': 'po_1'}, {'amount': -5000, 'country': 'US', 'currency': 'USD', 'id': 'po_2'},
       {'amount': 0, 'country': 'US', 'currency': 'USD', 'id': 'po_3'}, {'amount': 3, 'country': 'US', 'currency': 'USD', 'id': 'po_4'},
       {'amount': -9999, 'country': 'US', 'currency': 'USD', 'id': 'po_5'}],
      {}, ['chase', 'citi', 'chase', 'citi', 'chase']),
     ('zero amounts', {'X': {'EUR': ['a', 'b']}}, {},
      [{'amount': 0, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 0, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'}, {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'},
       {'amount': 0, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'}],
      {'X': {'EUR': {'a': 50, 'b': 50}}}, ['a', 'a', 'a', 'a']),
     ('first payout negative', {'X': {'EUR': ['a', 'b']}}, {},
      [{'amount': -300, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 200, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': -100, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}],
      {'X': {'EUR': {'a': 40, 'b': 60}}}, ['b', 'b', 'a']),
     ('down partner keeps target, by volume', {'X': {'EUR': ['a', 'b', 'c']}}, {'b': False},
      [{'amount': 500, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 300, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': -200, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': 900, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 100, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}],
      {'X': {'EUR': {'a': 20, 'b': 50, 'c': 30}}}, ['c', 'a', 'c', 'c', 'a']),
     ('different amounts, three partners', {'X': {'EUR': ['a', 'b', 'c']}}, {},
      [{'amount': 1200, 'country': 'X', 'currency': 'EUR', 'id': 'po_1'}, {'amount': 50, 'country': 'X', 'currency': 'EUR', 'id': 'po_2'},
       {'amount': 3000, 'country': 'X', 'currency': 'EUR', 'id': 'po_3'}, {'amount': -700, 'country': 'X', 'currency': 'EUR', 'id': 'po_4'},
       {'amount': 999, 'country': 'X', 'currency': 'EUR', 'id': 'po_5'}, {'amount': 1, 'country': 'X', 'currency': 'EUR', 'id': 'po_6'},
       {'amount': 2500, 'country': 'X', 'currency': 'EUR', 'id': 'po_7'}, {'amount': -2500, 'country': 'X', 'currency': 'EUR', 'id': 'po_8'}],
      {'X': {'EUR': {'a': 60, 'b': 30, 'c': 10}}}, ['a', 'b', 'a', 'a', 'b', 'b', 'b', 'b'])]}
BIG1 = '--c-abbc-aabccaac-abbabcab-caa--cabbcaa-cac-b-caa-ac-bb-caca--acbaca-abca---ca-acbb-caacb-aa-abcabb-acb---c-abcab--abcab-caac-a-ca-bc-aab-a---cbaab-cbacaac-a-bcbac-a-cabac-abbc---a-ca--a-baa-cab--bc-a-bca--c-a-babccaaacbcb--acacaabacaab--c-cbaaa-b-ccaba-b--acbca-acaabcbaacbaccaabaacab-cabb-c-aab-bcac--b-a-babacaa-b-bc-acca-bcaac-b-ac-abaacacab-baacc-ba-a--bacaabbac-bacb-aabc-aba-cba--aacbbacca-babcaa-ca-ba-b-cabac-c-b-aabaa--bcaa-ca-b--abccabc---acacaacaab-bca-c--abaabca---cbca-b-ac-ab--baca--cca-a-ca---cbab--acbaacacaba-ba--ccbaaabacbcabac-a--acabb-ca---abb-ca-abcc--abca-a-abc-babc--aab-a--cab-acababc-caaacbabacbcabcabaaabbc---aa-bca--abc-ca-ab--caab-ba-cba-a-cac-cac-b-aaba-cbacca--a-caca-----babc-acaacb-cba-abcac--aa-cb-aacbca-bcaba--a-baacacb--ba-b-c-abababa-acc-ab--ab--cacac-c-aabbacaab-a-cbaca--c-b--abaa-bc-aacab-bcaaab-aba-c-b-ba-acc-baaabcbaac-bb-caacabcbaa-aba-bb-accbab-aabbacacaab-bcacabca--cabab-a-c---cab-bcaa-ac-abccbababaccaa-a-bbcacbac-aa-bbcac-acabcaa-ababcba--caba--cc-b-aa-cb-aabababccaaab-ca-cb-ba--cacbaabacbac-a-bacacac-bbcaa-bbcaacabab----bc-aaba--baabacbacbaababc-bacabcaabc-abc-cbab-caaac-b----abcc---a-acabc-aac--abcba---acabcaacbcaaba-abcacbaacbc-abaabcabbaca-caabc--bcaabaab-bccaabcaabcaac-abbabcaca-baabcaabbcca-caaacabbc---ca-acaacabbcacaca-bbcaaba---bcc-aacab-caacbbabac--aa-ba-bcaa--b-b-ca-bc-aabb-cabaacbcaab-aa-bab-cb--acab--cabcababa-cacaa--ba---b--b-ccaaba---abb--cacca-bc-a-aba-cbaa--bca---ca-caab---bca--c-b-a-acbaa-a--bc--abbccaabaa-bcbcaabcaba-abacba-acbab-b-caab-bcaaabbccabaaaca-c-a-b-cbac-a---caab-ababcc-aa---bbccaaabcbcacaaabbac-abcca-aab--bcabacaacabcc--aabbccaaabcbcaaca-cbcaab--aabbabc-aaba-c-bcba-baaca-bbcaa----b-aaca-cabab-b-cacbacacba-ab--c-aabcab----aa-b--a-b-ccacaaacbcaab-ca-bc--a-abcabaacac--abcac-c-ababab-cb-aaacb-ba-abccab--a-bacacab-bacaab--caccababa-caabc-a-ac-ac--ab-b-acb---aac-bacbabac-aabccabab-cabacbc--aabba----bacababab-caaca-bb-c---ab-aca--ab-abcb-ca-ac-baca---bca-abcacaaba-babcaccaabc--baa-a-bcca-cacabca--babc-ca-aa-bbac-acbaba-ba-ba-acab--b-cacb-aaabcca-bbcaaacbabbac--a-abca--bac--bbaaca-c-bcaabc-abaca-a-b-caccbaabc-aaca-b-bcaacba-c--ac--ababacb--a--c--cabcaabc-accaacaab-cbcabacaabcaac-abcb-a-accabacb-ca--acacac-a-cbaab-ca-a-cac-bab-abcacacacbaab-c-caa-bac--a-aba-ba--c-acbbca--ab--ccaa---c-baac-aab-cabcaba-cacacacbb-a-b--caaabcabb--ac-b--aaabbcc--aabcaca----bacbaa-bcaa---c--bc--abaabcacaabca--abbac-cab--a-bab-caba-ccabaacaabca----bab---cac-babaa-b-c-caa-ca-abbc-a--cac-aab-bab-ca-bc-a---bca--cac-abbaccaaca--cba-c-cabacaac-ab--bacabcabc----a-b-a-c-abbca-aab-cb-cac-ab-a-babac--aabbcaaa-babccbaa-acb-b-ca-acaca-bb--aab-cac-abacba-acaccabcaab-cac-abca--ac-abac-ab-b---abaabcc--aa-babc-a-caba-bccabaabab-caabb-cacbacabaa-cbcabcacaa-cb-a-bca-baaca---b-acbcaa-abcaca-bcb-aababcabaacbacaacbcba-ababca-ba-c-b-cac---aacaaba-b-b-cc-a---cabaacacbcaaa-b-bccaa-bbac-aabbcaacbb-abacb-aabab--acbc-a-abccaca-aba-bca-a--cabcba--cacacb--a--aabba--b-cabc--ca-a-b-----ba-a-cacc--ab---a-abb--accbaac--abc-ba-aab-bacbca-aba--b-abacbc-aa-abcc-baaa--b-bcc-aabacbaabacc-baab-a-bbca-c--aaac-a--b-ab-cb-a-cb--caa-baababc-c-babacaab-cabaabcab---abc--c-abaa-babbcabaa-bcabaabcc----abcaa-cbab--caabcabcaabcbcabaa--ca--b--acca-bcbaaab-bab--acac-a-cb-c-aabab-b-ca-c--aa--bbcacaabcc-abaacbbaac-bcaba-aba-bab-ca-acb-a-acabcabca--cbaabccabca-aa-b--caa-bcbcabaabc---ac-aabacaba-c-bca-aabcabcc-a-babac-cababc-bacaa-baccaa-c-a-bcacbacacaa--cbabcacaab-ac---bacabbaccaac--b-aababbaccaba-acbabacabcc-aac-abac--a-ccb-aacbaa-b--aacbb-acca-aa-cababc--caba-bbabaaccab-a-b-a-bcacaabcba-ab-cabbcca--baa-b-abcababca--bcabaabc-aca--abca-cabaccabbacaac-cba-b-a-aabbcaa-cb-a-a-b-bc---caa--ca-abb-ccaabcaba-acb--caaacbbacc-ab--a-baccaa-b-aabccacabaabc-caab--caccb--aaabc---caa--bcbacab-aabccabaab--cab--c-cab-abac--caca-baa--cca-ab-bcab---ac-ab--a--bbabcaa-cb-ca-a-cbac-a-b-aab-bac--aa-babc-ac-ab-acbaba-cb-acacabac-ba-acaccaa-bcba-c-acb-ab-aacc-b---aacababb-c-aacac-baaa--bcbacaacbb-ca-a-c-bac-bab-aaabb-cabca-a-ab-ac-bba-cabaa-bbc-abcaabbc--aa--cbaa-c-baa-bca-baabaca-cbab-caacacbbcacacaaa-cabca--bba--a-cbaca-acacba-acabacbabbacbaa-bbabaca-a-bab-babcacca-ba-acaca-cba--ca-ab-caacaccab-aca--a--cba--bc-a-cabc-a-ab-cacabaab-acabccaaacacabca-c--baacb--a-bc--acacabababbaacca-c-aac--a--cb--bac--aa-babca-caccbaa-baacbabacb-aa--b-ca-cabca-cabacb-a-b-ca--ac-baaca--b-ca-c-a-cb-a--c-ca-c--baa-ab-bc-c-aabab-cab-a--c-c-ba-abcaaabba-cba-ab--acbacb-aacabca-c-aabcbca---caacababca--a-acabc-cacaa--c-ab-b--caabca-cc--a--aacbab-ca-ac-caacb-baa-cca----b-a-ccbaaabcca-abc-c-abbacab-ac-aba--b-ababca--c--bcaacbaacab-babaac-ac-b-ba-abca-bc--aabc-aa-bccb-abaaba-acbbacaacbacc--acabcaaba-b-ac-c-abac-ba-a-ccab-b--abaca----cabb--caaabbab-acabccaabcc-acbaabaa-bb-ccaca-aba-b--ca-b-abaabbca-abcaba-b-c-c---aa-bcbab-ab-a-b-cabababaab-a-c-abc-c-b---a-aab-c--bac-abb-acabc-ac-aca-aacbbaabab--c--caba-ca--abbcabaaca-ca-c-ba-acba-bc-ca-acaab-caabcc--baabcbabaa-a--c----b-abba-baaca-bc-caabbcacb-aa-a-bbcacabac-acacc-a-bacc--acaac-abcbcaabbaacba-caa--baccaab-bcac-abca-abbcacaa-cacb--caababcbababcca-bacac-aabab-caacbab-aacbaab-babacbcababca-ac-bacaaabba--cacb-a-b--abccaaabccb-aac-acabb-ac--ab-ab-abca-abab-ca-cbaabb-caacac-acbaacbaa--bbcaa-bab-c-accba-aacbbacabaabc-baaba-ca-bbcacc-a-ca-a-baa--bb-c-cac-aa-baa-bcacaacbab-c--aababcacb-acac-aa--abcba--caa--bb--cca-abab-c-aab---ca-ba-cbaacba-a--cabbaca-b-cab-cb-caabbca-abccaa-a-bbaccaabcbaccaacbaca--c-abc-ab-aacaa-bcabcac-a-babcac-ba-c---abcacab-a-cb-a--b-acaacb--bca-aab---c-baacabbabc-aacacbacacab-ab-bacc--aabccaacab-cbabaac-bacacaabca-b-cbcaca-aba-a---bb-cabcacaac--bc-a--c-aabcbaa-c-ca-cbaaababcc--babcaba-bca-aab-ab--aba-c--bc-ac--acab--acacbacaabcab-cac-ac---ba-abc-aab-bac-bcaacabcacaacbaa-baca---a---bb--c-a-ac--b-caca-a-aba-bc-abbacb-acbaaba-b-cca--caacabb-ac-a-bababccaca-abacb-abacb-caba--acba-cbabc-aababc-aacac-----c-baabab-acac-baaccaa-cb-acabb-ca-acaa--bacba---bbacacaba--abcac--abbaab--cabcacabacaaccabacacabcacba-bccaab-ab-abc-ca-ba-ab-ba-accb-abaab-a-cab-ab-aabca-ac--a-bcac-bbaa-bac-ab-cababcabcca--bb-aacac-b--aab-bca--c-ababcca-baaa-cbbcaa-acabaca--babbacbac-a--acba-ac-ca--abc--a-babbcaaba--cbac-ba-abcacaa-c-bbcaaacbbaa-cbaacbaacc-aa-bca-cbca-a--ba-b-cca-ba-caaca-bbccac-aaababbabca--abba-c-bcaacaacbacaac-baac-bacb----caabaca-aba--cbbabcac--aa-acabacbbaacb-acbaab-ba-c-a--b--ba-acc--a-bcbaab---accb-aca-ab-caaabcbaaca-b-ca-ccaac---a-bcaca--abcacaab-caacabacbcb-a-abccabaac--ababcaba----babcacabaabccaba--baa-abba-bcca-a-babc-aab-bcabccabaaabbabc-acbaac-b-caa--cac-b--ca--aa-bab-ca-bacb-abca--aaba-b-bacc--ab--c--aaab-c-a-b-accbaba-cacca-acbab-aabcbabcaacb--a-aac-bacabbaa--cbc--aaab--cbaaca--cabbcca-babaa-c-cbaa--bcbab-a-cac-aacabcac-aacba-bababc---acabaabacca-abbc---aaccb--aba-abcac-ac-ab----ccaab---acaabbc-a-acbaba-bca-b--caaabbcaab-aba--cbcabacabacc--ac-b-a-ba-a-abcb-ac-aab-c-ca-bca-aa-b-a-caca-c-a-babca-bc---aabc--cabaa-cb-ab--aacbab--caabc-a--ba-b-abca-babacbabacca-a-ba-c-accaa--b-b-cacaacac-bca-ab-cc--baa-cb-c-aaa-c-abc-baa--bbcca-caaab-bccacabcaabccaa-ac-bbacabb-aacabc-aca-bca-cbcba-abbaca-bacaabc-aacb-acabcabcacbaa-bbaca-c----a--aca-bcac-aba-bcacbcabcabaaa-c-babcaba-baabb-abccaab-aa-cbba-a-c-cbaa-b-a-b-abbcaabca-cac--a-abb-caca-b--a-ba-ccababca-c-acabccab-aaccababcaac---bcab-aaccb-acabcaaab--bc-caabc-abaaca-cbaacabca-bccaa-abc-ca-cab--ca-baabcc-aaabb-caac-c-aa--bb-ccaa-bbaa-cacbabca--cbaa-cba-a--cbc-aabcb-abacabcaba-cabb-ac-aac-b-a--c-abbabca-a-ca-a-bc---abcac--c-a-aa--b--a-bb-cacbabaa--b--caa-bbc-a----abcbabcaabca--acbcaacb-a-baaba-ab--cbcaacaacb-bcaa-ca-abbca-acba-bcc----abc-aa-cababa-b-b-acc--aca-ca-baaa-bab---b-cc-a----abba--ccaa-abccaba--bcaabbca-bc--a--a-bb-a-ba-ccaaba-babba-cc-aaa--bcbacab-b-acaca-cacba-ba-acaabcabbacb-aaa--bbcaacc-baaacba--ca-bccaa--bab-a-c--ab-ab-ac-aabacbabc-caa-c-bc-aba-a--ccababa--bccaabb-ca-abb-a-cacacac--abacab-ab-cacaba-b--aa---b-ccabcababccaacabb--caa-bcaacac-abac-c--a-b--bab-a-cbaaab--ac-b-aacb-baaca-b-cac-b-aabacbacab-aa--abbcac-acba-a-c--acac-c---baa-a-bcabca-ba-acbcaa---acabcbca---baabbacca-b-aa--cbaacbbacba-a-bbacaabbc-c-abac-acbaaa-bc-caabab--ca-a-cba-bbcaac-abacacaca-cb-bcaab-aabbca---b--ac-abbcab-a-abccbacaacacaabc-abacac-aab-cabbaca--b-aabbaccba---bacabacbaab--ac--baacbaab-c--aabcacb-ca-baab---cacabca--ba----c-ab-c-bac-ca-aa----bbcacacaa-ba-bb--ca-caa-cacbcbaab---caab-abcaa-bbaca-acc---abc-aaabc-ca-abbccaabba--c-a-baabbacc-babaacab-bc-abc--acab-aaccbaaac-b-bac---ababacb-acabacaba-ca-b-ccaacbaabaa-bcbaca-cba-caa-acbba----a-ccaba---cbc-a-acba-cacab-a-ba-bacc--a-acb-accaabccacb--aa-cacac-b-acacababa--bb-a-ac--bc-a-caaacbba--cabacc-aac-a-bba-b-cc-aabbabacaa-cbaabca-abcacac----ab-acbb-a----baacaccaabccaacb-b--a-a--ccaba-bcabaaa-cab--acab--cc-aabbc-cabcaabaabb-ca--acb-cacaacaa-b-bca--baccaba-b--caac-b-cabacabcca-bca-acbabababacaabc---bcacabaa--cabcacac-a--c-a-b-c-aabba--cabac-bac-a-cb-a--ca--babacca-cbaa-abc-a-abbac-a--cca-abc--a-bcc-aabaabcb-aba-ac--cab-aca--bcc-a-a-abb-caca--a-babcaabcbac--ac-aabca-b-a-cca-baaabb-caacbc-abac-ababa--c-baacc-acababc-ca-ac-aca-caba-b-abcaa-bc-ab-aacbcaabcbaacba--b-ac-ac-bacbaaa--bc--babcaaacabb-a-cca-caba-ab--cb-ab---a--caba-bab--caabbcaacacb-b-a-a-bcaccaabbabacaaca-c--abccaaa-babcb-ac-a--caa-ca-ca-bb-ca-aba-bbcacab-bacb-a-abba-aca-b--a-babbcaaca-bc-caa-ca-ba-cabcca-b---acabb-a-a-cbc-aaabacabacab-c-b-acacb-abac-aacabacb-cabcaab--ac--bc-a--acbc--aba-ba-ccacaaac-bba--bca--aabc---cbaaa--bbac-cab---ababaa-cbabcac-caba-a-ab-cacabcacababcaabbc----a-bcaabca-ccaabcb-aabcba-aba-ac-b------ca-a-bbcaabac-cab-aacbc-ababccaaa-ba-b-abba-c-ba-ab--acbaacc--abacac--cba-ba--abcaabbc--acaa-c--bbacca-ab-c-ac--acbaaacabc-bac-a--a-bcbcaaa-babc-bacabacbaab--bc-c--a--ba-abaabb-acbac-ababaacacabcac-cbabab-ab-aa-bcabb-ca--aab-baca--cbabbacb-a-aba-abcacba-accaac--bb--ac-ac-ab-abccac--a-a----ab-cac--cbaa-c-bc-aaabc-aab-cab-ac-c--ab-abc-abcaca---ab-b-ac-b-ca--aa-c-bacacc-a-ba-caab-bc-ca-a-bcaba---cab-ac--a--bcbabaaab-c-caa-bcaa-babba-cacbacababac-bc-aaa-bbcabccabaab-abac-ba-bacaa-c-bba-ca-ac-abc-a-ccbab--caa-bbacaab-c-accacabc-aa-babab-caaab-ccaba-ca-a-bba--b-c-abccaaaca-b-cbc--abaacbabcaaa-b-c'
BIG3 = 'cclbhllchclhchbchchlbhhcccccblccclcccbcccchcbccbcllcbclcccccbhlbchcbccbcchchhhcbbhlbbhcclccchccbcbcccccbchchccccbbccchcblbccclbbccllbbbhhbcchcclhlhhhcbclblcbchccbclhlchcllccclchcccchhchcchlbcblchchhcchhhcccchlbbhcbclccbbcccccblchbcllcblhclcchhlclcbhchhbclbccchchllhhhchhcchlcclccchbhcbcclcccbhlbcccblcbccccbccbcccccbcccbchhclccchllccllcccclcclhchcchbcbbchcchchcchcccclcclcbllbhhbbbclclcbccbbbchhccchbcchhccbbccbclblhbhhcbblcccchbhchcchbccccccchlccbcchbccchhchcchbhclccllhchlclcccbblllbcbclccbhbhchclcbclclcccbccccbbcccbcccchcchcblllclcbbbccbccbccbcbclhhhccchccclclcchhchhbclcbhbcbcbclccbchcccchclcccbcclcccbbcclhllchcbcbchlhhbclcccbhhllbhcccccbclllhhcccclbcbccbchccchlbhblhbllcblblhcbhccccccchlbclccbbcblccllchchcchbbchblhchccclcllclccbhblchcchcclclcbccbcbbcccccclhhchllcchbccblhcclcccbclcbhclcclcccbbccccccbcclhcllhcbhlccbbbclchccchccccbcbhhcbbblchcchccccccccllccbcbbbcbllbcbbcbllbbcclclchcbclhlccllcbcchbbchbcchhlccccclcccclccchhbbclclcbcclchcbcchbhcclhcchclclbchclllhcllccclcbccclhchcclcbcccccccbclhccchcbhlbbbbcbhclcccbbcblcllclclclhccbhhhhllclbchccclcbbcllclccblcbblhbchlcchbbhbccbclbcbcblcbcclbhlbbcbblclbchchbcchbcchlbccbcbhccchcbccclccbbblcbcclccbhcclbchclccccclccccclchllbccccclclbcchccchccclccclhlllhcbcblccbhbbbhhccbchcblhhclcbbhbbbccbchcchlcbcccccbcbhclhbhlblclclclclccccbbblchbbhhllccblccccchclbclllclblhclccchbbbccchbccclcbbchclccbhclhcchlbclclccblcbcbccbbbccccccccbllhchccchhchbcbcbblbclchhcchchhhcccblcchlcccccblhcchcchbbchclcbhlbhlchchbbcbhcllllccbchccchhccchhchclcclccchhclcbcbbblccclcbbhlchchlchcbccbcbccblhcccbccchbbcclccbclbccbhhhhchcblclccbbcccbcclhbbccbcchcccccchbhhbbcbblccccllclccllcbbcclbcchhlcchccccbhcchcccbbbblclclccblbchbblchlhchhccccclcllclhbcccbcccchchhccchbclhlhbccbhccchcccbbbcbcchchccchcbcccccccblclhccclccclchhllcclllchcbcclhcbbccccccchcchbcchccbhbccchcchhblclblhhbhbhcccblclcbclhbcclclclclhcbbccbbccbchhccbclbcbcllhlcccbbccbbcbcbhcbcbbbhhhhlhchhbhhbcbbccbcchbbchhlcccblcclccbhcchcbchbcchccbcbcccblccchlchlcccclccbchlhclcchccccbcbbcclcclclhbcchccccccllchhcccccccccclcchcccccchccllcclccccbclcclbchcbbblcchchcclbbclbchhcccclbblccclcclclhcblcclbbcclcccccchclhbccccbcccbcchhbbcbcbhccblchlcchlbcbcchhhlbbhhhchcchhlccllhccllclchchhcccccbllbccblhcbcbcbchbcbcbbcbchhcchhhlhhlcllcclhbbchlclhchcchbcbclcchlcbblcllbblchcchhbchlccllcccclcccbclhcchbbhclhbcbcchclcbccbhlhbbcchccbcbclcbclcchcccccclcllcccclchbcbclcclclcbbhcclhclbccccchllchcclclccclcblccccchhcbbhchcbhcchlbhllhbhchcccchhhlhcchhccbbbhclcchbcccclhcclchbcccccccblcbbccbcccbcccbccbbccclchclccbcchcbccbccbccbcclbbbccbcccccchclbccclcccbcchcbbhhbcbcccccchbchbcclcblccllchbhchhcbbhchlhchbhlcccclclcllllcbhbcchclhccchhhccccccbllbcccccchcccbcchhcchccchcbccchlccclbhclchhhclclblbhhbclbccccclblhlhbccbblllccclcclcchcbhcccllchccchcbcccccclcbccbcbhccchlcbbbclccclclhchblclcccccccbcccbbbbcchlllcbllhbbhbbchchblbcccbcclcbcccbclhblcbccbbbhclcclbblhbbbccbcccbbbbbbcbccbbchlccclcchblbclcclclchhhhbbchchcbbcbbchlcccchlccbhbcbcbcccccccccccbcblclcccbhbchcchbbcbhhcbbccccbbhchbhllccbclclccbhccchbccclchcchcchblccccclcclcccbhcccccclcchcchhcccbhclcbbccbclcbllhlhhhhbclchblcchchccchccbclcbhcccccbccbllhlclcbccbbcccllhllchhhcbcbchccblcclbhbblcclbcccbbbclcccccbcclchlbbchclccbccccblbcchlcccclcccccccchcbcclbllhbcchcbccllllbbcchhlcllblcccccclchlcccclclllcclcbbccbchcccccchhbcccchhhchhcbhlbccllclhclclchlchbccbhccccchcccccclbhhccchhlclcbbbcccchlchlbccbcccccccccbclccccclbchcbcbcbbchlhhchhcblchclhchchbhlbhhbhlccbccchclhccbcllcbhbclcclchcccccchcclclccccblchccbbchccchbbclhchhcccclhhccclccccclhcllcclbhccbclbcbccccbccbcchchlcccblccbbccclhbccllclcchchchlccccbccccclcbbchccclcbcbcbhbhcclhclhchhhhhlcbchhcblhbhhclbbcccbchccbbbccbchbbllcccchblhcbcccbcbllbcchclclchchchbcblclcbcccccccblbclbllbcbhcchblchhcchlcblcccccbcbcccbchcchcblhlcccccclcclchhcclblclchbbbclcbchccchcchhchcbcbbbccclhchhlchbcbccbcbclccchchcchhclcccclcllcccbbcbchbhhhlbbbccbcccblcclccllclclccccchbhcchhccclcccbcclclhlcllccbccllclcccchcccccbccbcccbbchccchhhclccllbchhclchlhlbhlccclcllcchclccchcbhcbccblcllbcchcllcccclchclccccbcccccbccchbblbcbchhbbcccbccbchbbclcllllhbbcbcclccchcchbllbccccccccbcclclhcbcbcbbclcbcbcbbchhbbbbllbcbhhllccccchhhbclchcccccclbchcbcccclbhccccbhcccchbhbccccchcllccclclhcbbhchccbcccbllcclccclccclllcccbcbbbhhlclclhbclbcchbccchlhbbclchlblhlccccbcccccbccbccllblhcccchhhcccclcbbcccclchbccbbcblbchhchhchhhccbcbcccchbcccbccccclbcccbcbcccbbccbclhcchllcbcbhchccclhlcbhcllclhcllcccclbbcchhclcccllccbbcbcbhcccblcbbhccccclccchcchccbccccclhbccbccccbcccchhbcchcccchchcccllclcbhchhhlcbcchlcccbhblblhclcbcbcclbcccbcbchchcchbchllllclcbchlccclhcccbhccbcccclccbhcbbccccbbbhclblbccbcccbcbchblhchchcclhcbbhlhhlcccccbbccccbbcbbccbcccbbccbllclclcchblchchclccccccbhchbhhlhcblcbbcccbcccclbclcccccblblcclhbcbchhbcccclblblcchlclccbhlllclcccccccccllccccccbbccblcchchhhlbchbhhblbclhclcblbhclbcbhccclchclcbcbhbbhchccblcbhhccllcbcllcllcclcbblhcclblhchhlblchcccccbclhlhhchbcclclhccccccbhcccchchcclchcccbbchcchchcbclcclbccllcccclhcccbccbcllchlhhchbcccbhbchclbccchlbchccbbcccchccblcchhlcbclhclhcbcccbcbchcchhchcccccccclccbhchlbbbcbhcccblhccblbccclhlblclbccblccchblbhccccccbcccclccbchcblclhcbchcccclclchclbcclhccccllchchlcbccccccchlcclhcbclbcccbhcccclhhhbhhbchcccbhchcblhcllcccccchhhbbchccccclbclcccbcllbchhlhcbblbbblccbhccbcblcclclclcccchllcchbclcllhclcclbbbhhchhcccblclbccccchbbccccbllccbccchhcchlchhcclccclccbhcchchblhhhccllcclcbbchcccbllhchccchhhblclchclbcbhccccclhccbbclbbhcllcccclchcllhclbhchbllhccbhcccbcccchlccbbchccblccclhclccclbcchchlchlhclccchcccccccbchblclhcchchcccccbcccchlccchcccbhbhchcchlcbhccbclcccchbhcbbcbcllcbccbbhlllcccbhlclcclbccbchccccccclclcccclccclllccchccccbbhclccblcchcllccllbcbhbbcchcbbllcbcbcbcllcbbbhccchhccclhcbhhchclblclbcbhcbchhbhchcclcchcchllccbchclccccbbhhchccclccbccchcclhccbhhcbbcccccchcchchlcbclchcchbhccccccbccbcbccclbccbhlchcccbcblllclcclccccccccllcclccccbhblcbclccchllcccbcbccblcclhbbcccccclcchchcbccclbhhlchhbcccchccccbhclccchcbbbcccbcchlchccccccbbhcbclbhchclbchclhcbcbccbclclbcccchhcccchclccclhcccbhchbhhhblchhlhccccccbchbhchclhbcccccchcbcchccclcccbcccclbclclllhccchchcbbbbcclhchchccccccclchbbblccchchcccclbcccchcbcchbcbhccbchclbhcbclbccccbchclcbccchbbcblcclcchblhchclclccclclccllclcbbbcccccccblhcccllchchhcclblbhhbbcccbcchclchbccbhhlbbclhcbbchcclbccbcbhllccccbhbhhcccllccbccbcbccllbchhhccccchhcccbclcbbbhbbchhbcbclllhcbllccclclclhbhhlbccccllcclccbhchblcbhcbccllcccccclchhbccllchcccbccchlbllhbcclcbchlhlchhccccclcclblcccclhhchchhcblbccbhhblccchclcccbcccclbhbcccllbbcclcbclclchhbbbhcllcclcccblcccclhhlchlcccclccbchclbhccchchhcbccccclhhcccccclcccblcbcccccchcchchbchlllcccclhhcccblbccbhchhbccccchchlbhbbbbbhbcclbccbcchchbcbbbbhchlchbhhblccblcclcccclcbccccchbclclbccbblhlchchccbbbllcbccbccbbbcclccclcllcllllcchchlccbchbcchcccccbcbhlchhcchcclhchclcbcccbclccccccccbcclccbchccccclhbcchclcclclccblcbbhbbccccclbchclblhclbbbcchcbccbcbclbbbchlcccccbchhbccchcclccccchbcbccchhccclllhcbchccbcbchccchhbhccbbchcbhbhbhhblhhcbcbcbcclcclhcbbcbchhhccbccbbcccccccccclccccllchhlhcbhcccccbblhccclcclllcclhclbchhhchchllclbhcccbcchlbhhhcchhcbcccbchlbccccccccbchccbccbhchlbccchchhccclcbclclcclccccccblbclcclhbhhhclbcccbhbccccbhhllbllbbclccllchbcbbcbchchccblbbcbbcbchlhccbhcchchcchchchblbhbbccbcccccchhcccbhccchlccbccchbclhbcbcbcbchcclcbhhclccclclclhchcbbbllbbhccchcblbchbclcchchccccbbcbbccccbchccchbblblcccchccccchhbccbbccllcccbccchhcbccllchccbhclhcbcchccbclchcbccbhclcchchcclclcbhclhcbcccchcbhcchlcclcccccclhbbcbhccccccccbchclccllbcccbclcchccccblccclchhchhlchlccccbchlllhcclcchcchchccllbccclhhllchlcbcblcccchccchhblcchhcllchcbcchbbclcccbblbclccblbchccccbcclcbcccllllclcbccchccccbcbccbchhcchhhcbclbccchlcccbbclccccchhbbclccbbcchhhhhccccllclclcbhchccbcclhlbbcblcchllcbbchhcccccbccclbhchchcbhclccbbblccccccclclcccccccclcllhhcbcbbccbbcllcchbbbccclcbccbccbhbhclbllclchbcbllhccbcccccchbbbbchclccbchcbclhlcbhhcccchccclcllclclcchccbcclchclcccccccbcbblchccblccbcchhbbcbbcbcccchcccbccccbccccblchccclcccccbbclccbcccbcccchchclhcbhchhbcchcbchhcccccccbhhcclclcchbbchlccccbccccbbbccccbhcbhhchbhclhclcchchbcclhlhbcccllccclclcbhcbhcbclhhhclclcchccccbchcchhcchhlclcclbcbccchhhcchhhcchcccllclcccccchbbccclccccbchclhblccclcblcchhbcbccclblhhlccccbcccllccccccccbclhcchblcbllbllbcbbbblcchcclccbhhlclcchbbllhbcchcbhhhhbccbhclbcbclcclclccclccblcccbbbbblcccccchccclhccllccbllcccbchccccbclcccbhlhhccccbccbcclbcbcclclcchhhcccclcccccbbccccclchcclcccllcblccccclcbhhcccccbchhbhccbcccbccccchccblhblcclbhccblcchclhlbclcccclclcccclbhclhbbhbccccblccchcblbclhbclcccccbccchcclcclclllhhbchbchccbcchbhllcchhcbccchlcccclcbcchbccclcbhcclbbblchclblhbblccbhchhhbllclbchchchlhlcccccllbcccbcbhcbcccblclchbhclccblcccccccccchlclbbblclchbhccbccclchbclbhchclhccchbccbbbcblccbcbbhcblclccbcbchcbclccblcccllclhlcccllccccclllcbccccbhchlcccbccchclcccccccchhhllbccbbcclccllllccllbblccccccccchlcbccbccbhccccblclhlbhchlhccbchbcblbcccclhcbbclcllcbccccchccccllbccchlccbclbchbbbblchhhclbcbccbclclbbhchbchcchcbhhbhbhchbbchcbchbclclchchbcchlbhchccchlcccllcccbhcchclccchccccbcbcclcbcbchhbccclhcccchccbclbbclclchcchchchcccbhchbbhchcccclhhcccbclcclccclbchcbcclcclcclclcclclbhbchcchhcllhcbcbblcbccclcbcccccchcchlcccbbcccclccchcbhccllbccchchlchccchchhbccclccbbcclcclbhcchbcchbhccccbccbcllhblccbhcbhcbbcbcbcchbcccccchcclclhcchcbbchlhccbcccchhclchcchcccclhlcclclhcbcccchhccccbcbbclhlhcchhbhlhccclhclcblcclhlcllcchlclchcccchchlbhhcchcllcbbccccccccbbccblbcclclbhbbclcccclhclccbccccbclllllhbcccbblcbchcbccbcccclhcchccchchhhcllcccllcccclcllhcllccbcccclccccbccccclcbccccbhhccclclllbchccchlclcclcbccbbcchcbbhlhbccccclchcccccclcclchlbcbcbbbbccclhcbhccbbcbhlccccccccccccchhlcclhchlhbhlcclccbhhcbblllchlcccclcblbchhbclllchchcccchcclccllclcccclchhcblchchcclbhclchbccccbcbcccccccchlcchchcccbcchhchcccbcclchclccccbhlhhlclbccbbclchccllclbhhchcblbcbccbcbcblbccbcclbhchhlcclbhclhllclcllccccbhchhhhccbclclhhccbbcclccbchccblchhllcclccccchcbcbhbbccccchhhccchchhclcblccbhlhcclccbhccbhcchhbbchcbbccchchcccchbllbcchcchlcccchlclcccclchcccbclchcclcblhhbbcclccccbchcllhbcbbccbchlcccbhchcccchclccccllbccbcbccbccblhlhcccclcchcccccbhcclcccchhbcllbhchchlhchccbcccblclbcbchccchlhclclchcccchcchbblbcbchcbchhcllcllhclclccccbclchlbccccbccclchcbchcclchcbclhhcchccclcbbllblclclcbhclcchhblccllblbccbbhchcclcblbchcchlcllcllclcccchbbcbbbchbbbcllchcbcbbcbbhhcccbbbhcchhhccchcblchhcccc'


def _big_cases():
    rng = random.Random(11)
    big_tree = {"US": {"USD": ["a", "b", "c"], "EUR": ["c", "a"]}, "GB": {"GBP": ["b", "d", "a"]}}
    big = [{"id": f"po_{i}", "country": c, "currency": cu, "amount": rng.randint(1, 10000)}
           for i, (c, cu) in enumerate(rng.choice([("US", "USD"), ("US", "EUR"), ("GB", "GBP"), ("FR", "EUR")]) for _ in range(10000))]
    rng = random.Random(7)
    vt = {"GB": {"GBP": ["barclays", "hsbc", "lloyds"]}, "US": {"USD": ["chase", "citi"]}}
    vp = [{"id": f"po_{i}", "country": c, "currency": cu, "amount": rng.randint(-10000, 10000)}
          for i, (c, cu) in enumerate(rng.choice([("GB", "GBP"), ("US", "USD")]) for _ in range(10000))]
    CASES[1].append(("10,000 payouts", big_tree, {"d": False}, big, None, BIG1))
    CASES[3].append(("10,000 payouts with large totals", vt, {"citi": False}, vp,
                     {"GB": {"GBP": {"barclays": 33, "hsbc": 33, "lloyds": 34}}}, BIG3))


def _short(result):
    return "".join("-" if x is None else str(x)[0] for x in result)


def main():
    _big_cases()
    upto = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    passed = total = 0
    for part in range(1, upto + 1):
        print(f"Part {part}")
        for name, tree, av, pays, split, want in CASES[part]:
            total += 1
            try:
                if part == 1:
                    got = route_payouts(tree, av, pays)
                else:
                    got = route_payouts(tree, av, pays, split)
            except NotImplementedError:
                print(f"  TODO  {name}")
                continue
            except Exception as exc:
                print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
                continue
            compact = isinstance(want, str)
            ok = (_short(got) == want and len(got) == len(want)) if compact else got == want
            if ok:
                passed += 1
                print(f"  PASS  {name}")
                continue
            print(f"  FAIL  {name}")
            if compact:
                i = next((j for j in range(min(len(got), len(want))) if _short(got[j:j + 1]) != want[j]), min(len(got), len(want)))
                print(f"        first wrong payout: index {i} (got {got[i] if i < len(got) else 'nothing'}, want starts with {want[i] if i < len(want) else 'nothing'!r})")
            else:
                print(f"        routing_tree: {tree}")
                print(f"        availability: {av}")
                if split is not None:
                    print(f"        split_config: {split}")
                print(f"        amounts:      {[p['amount'] for p in pays]}")
                print(f"        routes:       {[p['country'] + '/' + p['currency'] for p in pays]}")
                print(f"        got:  {got}")
                print(f"        want: {want}")
    print(f"\n{passed}/{total} passed")


if __name__ == "__main__":
    main()
