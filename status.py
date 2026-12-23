#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Lewies
"""Read-only desktop view of rclone bisync inventories and JSON activity."""
import collections
import fcntl
import hashlib
import json
import os
import time
import textwrap
from pathlib import Path

from config import load

LOCAL, REMOTE, STATE = load()


def listing(path):
    result = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        parts = line.split(None, 5)
        if len(parts) != 6:
            raise ValueError('Inventory is being updated')
        if parts[0] == '-':
            result[json.loads(parts[5])] = (int(parts[1]), parts[2])
    return result


def changes(before, after):
    added, deleted = set(after) - set(before), set(before) - set(after)
    modified = {p for p in before.keys() & after.keys() if before[p] != after[p]}
    # Pair only unique content hashes; duplicate content is ambiguous.
    old, new = collections.defaultdict(list), collections.defaultdict(list)
    for p in deleted:
        if before[p][1] not in ('-', ''):
            old[before[p]].append(p)
    for p in added:
        if after[p][1] not in ('-', ''):
            new[after[p]].append(p)
    moves = []
    for key in old.keys() & new.keys():
        if len(old[key]) == len(new[key]) == 1:
            a, b = old[key][0], new[key][0]
            deleted.remove(a); added.remove(b); moves.append((a, b))
    return {'added': added, 'modified': modified, 'deleted': deleted, 'moved/renamed': moves}


def disk_inventory(base, stamp):
    current = {}
    def fail(error):
        raise error
    if not LOCAL.is_dir():
        raise OSError('Local folder is unavailable')
    for directory, dirs, names in os.walk(LOCAL, onerror=fail):
        for name in names:
            p = Path(directory) / name
            if p.is_symlink() or not p.is_file():
                continue
            stat = p.stat(); rel = str(p.relative_to(LOCAL))
            previous = base.get(rel)
            current[rel] = previous if previous and previous[0] == stat.st_size and stat.st_mtime <= stamp else (stat.st_size, '-')
    # Hash small rename candidates only, avoiding repeated reads of large archives.
    missing_sizes = {base[p][0] for p in base.keys() - current.keys()}
    budget = 32 * 1024 * 1024
    for rel in current.keys() - base.keys():
        size = current[rel][0]
        if size in missing_sizes and size <= budget:
            p = LOCAL / rel
            before = p.stat()
            with p.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha1').hexdigest()
            after = p.stat()
            if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns):
                current[rel] = (size, 'sha1:' + digest)
            budget -= size
    return current


def activity():
    stats, phase, completed, errors = {}, '', None, False
    finished = set()
    try:
        with (STATE / 'progress.jsonl').open() as stream:
            for line in stream:
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                msg = item.get('msg', '')
                if isinstance(item.get('stats'), dict):
                    stats = item['stats']
                if 'Path1 to Path2' in msg or ('Do queued copies to' in msg and msg.find('Path1') < msg.rfind('Path2')):
                    phase = 'Local → Proton Drive'
                elif 'Path2 to Path1' in msg or ('Do queued copies to' in msg and msg.find('Path2') < msg.rfind('Path1')):
                    phase = 'Proton Drive → Local'
                if item.get('level') in ('error', 'fatal'):
                    errors = True
                if msg.startswith(('Copied', 'Deleted', 'Moved', 'Renamed')):
                    kind = item.get('objectType', '')
                    destination = ('Proton Drive' if phase == 'Local → Proton Drive' else 'local' if phase == 'Proton Drive → Local' else '')
                    if msg.startswith('Deleted'):
                        destination = 'Proton Drive' if 'protondrive' in kind else 'local' if 'local.' in kind else destination
                    finished.add(item.get('object', ''))
                    completed = (msg + (' on ' + destination if destination else ''), item.get('object', ''), item.get('time', ''))
    except FileNotFoundError:
        pass
    return stats, phase, completed, errors, finished


def wrapped(value):
    # Plain text prevents filenames from being interpreted as tooltip markup.
    return '\n'.join(textwrap.wrap(str(value).replace('\n', ' ↵ '), width=66, subsequent_indent='  '))


def amount(value):
    value = max(0, value or 0)
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB'):
        if value < 1024 or unit == 'TiB':
            return f'{value:.1f} {unit}'
        value /= 1024


def describe(delta):
    total = sum(len(v) for v in delta.values())
    parts = [f'{len(v):,} {k}' for k, v in delta.items() if v]
    return total, '  ' + (' · '.join(parts) if parts else 'No changes detected')


def build(running, result, initialized):
    stats, phase, completed, log_errors, finished = activity()
    error = bool((running and (log_errors or stats.get('errors', 0))) or (not running and result and result[0]))
    sections = []
    active = stats.get('transferring') or []
    if running:
        lines = ['CURRENTLY SYNCING' if active else 'CURRENT ACTIVITY']
        if active:
            for transfer in active:
                lines.append((phase or 'Transferring') + '\n' + wrapped(transfer.get('name', 'File')))
                size, done = transfer.get('size', 0), transfer.get('bytes', 0)
                percent = f' · {min(100, done * 100 / size):.0f}%' if size > 0 else ''
                lines.append(f'  {amount(done)} / {amount(size) if size > 0 else "unknown size"}{percent} · {amount(transfer.get("speedAvg", transfer.get("speed", 0)))}/s')
        else:
            lines += [('Applying changes: ' + phase if phase else 'Checking local files and Proton Drive…'), f'  {stats.get("checks", 0):,} checks · {stats.get("listed", 0):,} entries scanned']
            for name in stats.get('checking') or []:
                lines.append('  Checking: ' + wrapped(name))
        sections.append('\n'.join(lines))
    elif error:
        sections.append('SYNC NEEDS ATTENTION\nLast sync failed. Pending counts may be incomplete.')
    elif not initialized:
        sections.append('SETUP REQUIRED\nInitial synchronization has not completed.')
    else:
        sections.append('SYNC STATUS\nWaiting for the next scheduled check.')

    up = down = None
    conflicts = set()
    local_delta = cloud_delta = None
    try:
        paths = list((STATE / 'bisync').glob('*.path1.lst'))
        if not paths:
            raise ValueError('Waiting for a complete sync inventory')
        p1 = max(paths, key=lambda p: p.stat().st_mtime)
        p2 = p1.with_name(p1.name.replace('.path1.lst', '.path2.lst'))
        base1, base2 = listing(p1), listing(p2)
        disk = disk_inventory(base1, p1.stat().st_mtime)
        cloud = base2
        # .lst-new is a scan result. Accept only a stable, fully parseable file
        # from this run, and never treat partial scans as cloud deletions.
        new2 = p2.with_name(p2.name + '-new')
        fresh_cloud = False
        if running and new2.exists() and new2.stat().st_mtime >= (STATE / 'run.lock').stat().st_mtime:
            # rclone logs the delta phase only after both listings are built.
            log = (STATE / 'progress.jsonl').read_text()
            if 'Checking for changes' in log or 'Path2 checking for diffs' in log:
                before = new2.stat()
                candidate = listing(new2)
                after = new2.stat()
                if (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns):
                    cloud, fresh_cloud = candidate, True
        local_delta = changes(base1, disk)
        cloud_delta = changes(base2, cloud)
        if running:
            for delta in (local_delta, cloud_delta):
                for kind in ('added', 'modified', 'deleted'):
                    delta[kind] -= finished
                delta['moved/renamed'] = [(a, b) for a, b in delta['moved/renamed'] if not {a, b} <= finished]
        up, local_text = describe(local_delta)
        if fresh_cloud or (not running and result and result[0] == 0):
            down, cloud_text = describe(cloud_delta)
        else:
            cloud_text = '  Checking…' if running else '  Unknown until the next successful check'
        sections.append('PENDING CHANGES · estimated\n'
                        + f'↑ Local → Proton Drive: {up:,}\n{local_text}\n'
                        + f'↓ Proton Drive → Local: {down if down is not None else "…"}\n{cloud_text}')
        touched1 = set().union(*(set(v) for k, v in local_delta.items() if k != 'moved/renamed'))
        touched2 = set().union(*(set(v) for k, v in cloud_delta.items() if k != 'moved/renamed'))
        conflicts = {p for p in touched1 & touched2 if disk.get(p) != cloud.get(p)}
        if conflicts:
            error = True
            sections.append(f'NEEDS REVIEW\n{len(conflicts):,} files changed differently on both sides')
        age = max(0, int((time.time() - p2.stat().st_mtime) / 60))
        sections.append(f'FILES\nOn this machine: {len(disk):,}  ·  Proton Drive: {len(cloud):,}\nCloud inventory: {"current scan" if fresh_cloud else str(age) + " min ago"}')
    except (OSError, ValueError, TypeError) as exc:
        sections.append('PENDING CHANGES\nCounts unavailable — ' + wrapped(exc))
    if completed:
        action, name, timestamp = completed
        sections.append('LAST COMPLETED' + (' · ' + timestamp[11:19] if timestamp else '') + '\n' + wrapped(action) + '\n' + wrapped(name))
    if result:
        sections.append(('Last successful sync: ' if result[0] == 0 else 'Last failed sync: ') + time.strftime('%d %b, %H:%M', time.localtime(result[1])))
    sections.append('Counts refresh as scans complete.\nUnconfirmed moves appear as an addition + deletion.\nRight-click for options')
    synced = bool(initialized and not running and not error and result and result[0] == 0 and up == 0 and down == 0)
    if synced:
        sections[0] = 'UP TO DATE\nNo pending changes at the last check.'
    elif not running and not error and up:
        sections[0] = 'CHANGES WAITING\nWill sync at the next scheduled check.'
    text = 'ProtonSync error' if error else 'ProtonSync syncing' if running else 'ProtonSync ✓' if synced else f'ProtonSync ↑{up if up is not None else "…"} ↓{down if down is not None else "…"}'
    if conflicts:
        headline = f'Needs attention · {len(conflicts):,} conflicting files'
    elif error:
        headline = 'Sync needs attention' if running else 'Last sync failed'
    elif running:
        headline = 'Syncing…' if active or phase else 'Checking for changes…'
    elif not initialized:
        headline = 'Initial sync required'
    elif synced:
        headline = '✓ Up to date'
    else:
        headline = 'Changes waiting' if up or down else 'Waiting for next check'
    concise = [headline]
    if not synced and initialized:
        pending = []
        for arrow, count, delta, action in (
            ('↑', up, local_delta, 'upload'), ('↓', down, cloud_delta, 'download')
        ):
            if count is None:
                pending.append(f'{arrow} ' + ('Still checking' if running else 'Count unavailable'))
            elif count:
                # Deletions and renames are changes, not file transfers.
                if delta and (delta['deleted'] or delta['moved/renamed']):
                    label = f'{count:,} change' + ('s' if count != 1 else '') + ' pending'
                else:
                    label = f'{count:,} file' + ('s' if count != 1 else '') + f' to {action}'
                pending.append(f'{arrow} {label} · estimated')
        if pending:
            concise.append('\n'.join(pending))
    if result:
        stamp = time.localtime(result[1])
        date = 'Today' if stamp[:3] == time.localtime()[:3] else time.strftime('%d %b', stamp)
        label = 'Last synced' if result[0] == 0 else 'Last attempt'
        concise.append(f'{label} · {date}, ' + time.strftime('%H:%M', stamp))
    return dict(text=text, detail='\n\n'.join(concise), diagnostics='\n\n'.join(sections),
                error=error, initialized=initialized, running=running, busy=running or bool(up or down), synced=synced, localFolder=str(LOCAL))



def main():
    running = False
    try:
        with (STATE / 'run.lock').open() as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                running = True
    except FileNotFoundError:
        pass
    result = None
    try:
        values = tuple(map(int, (STATE / 'last-result').read_text().split()))
        if len(values) == 2:
            result = values
    except (OSError, ValueError):
        pass
    initialized = (STATE / 'initialized').exists()
    binding = STATE / 'pair.json'
    problem = None
    try:
        if binding.exists() and json.loads(binding.read_text()) != {'local_folder': str(LOCAL), 'remote': REMOTE}:
            problem = 'Sync pair changed. Restore the original configuration.'
        elif initialized and not binding.exists():
            # The original installed runner used this exact pair and state path.
            # Reading its inventory is safe; the new runner still requires migration.
            legacy_pair = (LOCAL == (Path.home() / 'ProtonDrive').resolve()
                           and REMOTE == 'proton:'
                           and STATE == (Path.home() / '.local/state/proton-drive-sync').resolve())
            if not legacy_pair:
                problem = 'Unbound legacy state does not match the original sync pair.'
    except (OSError, ValueError):
        problem = 'Cannot read the sync pair binding.'
    if problem:
        print(json.dumps(dict(text='ProtonSync error', detail=problem, diagnostics=problem,
                              error=True, busy=False, synced=False, localFolder=str(LOCAL))))
    else:
        print(json.dumps(build(running, result, initialized)))

if __name__ == '__main__':
    main()
