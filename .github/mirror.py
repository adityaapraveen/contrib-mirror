import datetime as dt
import json
import subprocess
from collections import Counter
import os

query = '''
query($from: DateTime!, $to: DateTime!) {
  user(login: "adityaapraveen-intervueio") {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
'''
start = dt.date(2025, 11, 21)
today = dt.datetime.now(dt.timezone.utc).date()
counts = {}
while start <= today:
    end = min(today, start + dt.timedelta(days=364))
    result = json.loads(subprocess.check_output([
        'gh', 'api', 'graphql', '-f', f'query={query}',
        '-f', f'from={start}T00:00:00Z', '-f', f'to={end}T23:59:59Z',
    ]))
    viewer = result['data']['user']
    if viewer['login'] != 'adityaapraveen-intervueio':
        raise RuntimeError('Unexpected source identity')
    days = {day['date']: day['contributionCount']
            for week in viewer['contributionsCollection']['contributionCalendar']['weeks']
            for day in week['contributionDays']}
    for offset in range((end - start).days + 1):
        date = (start + dt.timedelta(days=offset)).isoformat()
        if days[date]:
            counts[date] = days[date]
    start = end + dt.timedelta(days=1)
mirrored = Counter(
    subject.removeprefix('Mirror contribution for ')
    for subject in subprocess.check_output(
        ['git', 'log', '--format=%s'], text=True,
    ).splitlines()
    if subject.startswith('Mirror contribution for ')
)
created = 0
for date, count in counts.items():
    timestamp = f'{date}T12:00:00Z'
    for _ in range(max(0, count - mirrored[date])):
        subprocess.run(
            ['git', 'commit', '--allow-empty', '--quiet', '-m', f'Mirror contribution for {date}'],
            env={**os.environ, 'GIT_AUTHOR_DATE': timestamp, 'GIT_COMMITTER_DATE': timestamp},
            check=True,
        )
        created += 1
print(f'Created {created} empty commits for {sum(counts.values())} GitHub contributions across {len(counts)} days.')
