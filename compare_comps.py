"""Best ten characters for every pair of bond goals, by the synergy model."""
import itertools, sys, synergy as S
from units import UNITS, KEY
def grow(seed):
    """Fill a team up to ten, then swap members while that helps."""
    team = list(seed)
    ok = lambda t: sum(len(S.rows(n)) == 1 and S.rows(n)[0] == 'on' for n in t) <= 4 and sum(S.rows(n) == ('off',) for n in t) <= 6
    pool = [n for n in UNITS if n not in ('Aeon Aha', 'King Pom-Pom')]
    while len(team) < 10:
        team.append(max((n for n in pool if n not in team and ok(team + [n])), key=lambda n: S.power(team + [n])))
    while True:
        best = max(((S.power(team[:i] + team[i+1:] + [n]), i, n) for i in range(10) for n in pool if n not in team and ok(team[:i] + team[i+1:] + [n])))
        if best[0] <= S.power(team) + 1e-6: return team
        team = team[:best[1]] + team[best[1]+1:] + [best[2]]
cur = "Black Swan|Evernight|Sparkle|The Dahlia|Acheron|Welt|Lingsha|The Herta|Cipher|Mortenax Blade".split('|')
print('J5+A6', round(S.power(cur), 1), 'cost', sum(UNITS[n][0] for n in cur), 'idle', S.idle(cur))
old = "Black Swan|Evernight|Sparkle|The Dahlia|Lingsha|Hysilens|Cipher|Mortenax Blade|Kai|Acheron".split('|')
print('last match style', round(S.power(old), 1), 'idle', S.idle(old))
seen = {}
for k in KEY:
    m = [n for n in UNITS if KEY[k] in UNITS[n][1] and n not in ('Aeon Aha', 'King Pom-Pom')]
    if len(m) < 3: continue
    on = [n for n in m if S.rows(n) == ('on',)][4:]
    t = grow([n for n in m if n not in on][:7]); seen[tuple(sorted(t))] = k
for t, k in sorted(seen.items(), key=lambda v: -S.power(v[0]))[:7]:
    print(KEY[k], round(S.power(t), 1), 'cost', sum(UNITS[n][0] for n in t), t)
