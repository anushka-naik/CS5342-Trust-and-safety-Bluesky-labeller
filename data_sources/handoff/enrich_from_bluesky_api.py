#!/usr/bin/env python3
"""Fetch actual Bluesky post bodies & author profiles from public API.
Usage:
  python3 enrich_from_bluesky_api.py --limit 3
  python3 enrich_from_bluesky_api.py
Output: data_enriched.csv; no login, no packages required, no labels posted.
"""
import argparse
import csv
import json
import pathlib
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

API = 'https://public.api.bsky.app/xrpc/'
ROOT = pathlib.Path(__file__).resolve().parent


def get_json(endpoint, params, attempts=2):
    url = API + endpoint + '?' + urllib.parse.urlencode(params)
    last_error = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'CS5342-Student-Data-Collector/1.0', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.load(response), None
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, socket.timeout) as exc:
            last_error = f'{type(exc).__name__}: {exc}'
            if attempt + 1 < attempts:
                time.sleep(1.5)
        except (ValueError, json.JSONDecodeError) as exc:
            return None, f'invalid_json: {exc}'
    return None, last_error


def batch(items, size=25):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def main():
    p = argparse.ArgumentParser(description='Retrieve real Bluesky post texts and author profiles')
    p.add_argument('--limit', type=int, default=0, help='Only process first N rows for a quick test')
    args = p.parse_args()
    source = ROOT / 'data.csv'
    if not source.exists():
        sys.exit('ERROR: data.csv is missing from this folder.')
    with source.open('r', encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        sys.exit('ERROR: data.csv has no records.')

    fields = list(rows[0].keys())
    extra_fields = ['api_status', 'api_error', 'author_did', 'author_display_name', 'author_bio', 'author_avatar_url', 'author_verified_handle', 'created_at', 'actual_post_uri', 'post_language', 'post_like_count', 'post_reply_count']
    for field in extra_fields:
        if field not in fields:
            fields.append(field)
    for row in rows:
        row.update({k: '' for k in extra_fields})
        row['api_full_text_verified'] = 'no'
        row['post_text'] = ''
        # Existing notes are research hints, not ground-truth labels.
        row['ground_truth'] = ''
        row['annotation_status'] = 'pending_manual_review'

    # First fetch profiles by public handles, to resolve stable DID-based AT URIs.
    handles = list(dict.fromkeys(row.get('author_handle', '').strip() for row in rows if row.get('author_handle', '').strip()))
    profiles = {}
    for chunk in batch(handles):
        result, error = get_json('app.bsky.actor.getProfiles', [('actors', handle) for handle in chunk])
        if result:
            for profile in result.get('profiles', []):
                for key in [profile.get('handle', ''), profile.get('did', '')]:
                    if key:
                        profiles[key.lower()] = profile
        elif error:
            print('Profile request failed:', error)
        time.sleep(0.25)

    for row in rows:
        profile = profiles.get(row.get('author_handle', '').strip().lower())
        if profile:
            row['author_did'] = profile.get('did', '')
            row['author_display_name'] = profile.get('displayName', '')
            row['author_bio'] = profile.get('description', '')
            row['author_avatar_url'] = profile.get('avatar', '')
            row['author_verified_handle'] = profile.get('handle', '')
        post_uri = row.get('post_uri', '').strip()
        if not post_uri.startswith('at://') and row.get('source_url'):
            parsed = urllib.parse.urlparse(row['source_url'])
            parts = parsed.path.strip('/').split('/')
            if len(parts) >= 4 and parts[0] == 'profile' and parts[2] == 'post':
                post_uri = f'at://{parts[1]}/app.bsky.feed.post/{parts[3]}'
        if post_uri.startswith('at://') and row['author_did']:
            parts = post_uri[len('at://'):].split('/', 1)
            if len(parts) == 2:
                post_uri = 'at://' + row['author_did'] + '/' + parts[1]
        row['actual_post_uri'] = post_uri

    for chunk in batch(rows):
        valid = [row['actual_post_uri'] for row in chunk if row['actual_post_uri'].startswith('at://')]
        if not valid:
            for row in chunk:
                row['api_status'] = 'invalid_post_uri'
            continue
        result, error = get_json('app.bsky.feed.getPosts', [('uris', uri) for uri in valid])
        if error:
            for row in chunk:
                row['api_status'] = 'request_failed'
                row['api_error'] = error
            print('Post request failed:', error)
            continue
        found = {post.get('uri', ''): post for post in result.get('posts', [])}
        for row in chunk:
            post = found.get(row['actual_post_uri'])
            if post is None:
                row['api_status'] = 'not_returned_or_unavailable'
                continue
            record = post.get('record') or {}
            author = post.get('author') or {}
            row['post_text'] = record.get('text', '')
            row['created_at'] = record.get('createdAt', '')
            row['post_language'] = ','.join(record.get('langs', []))
            row['post_like_count'] = post.get('likeCount', '')
            row['post_reply_count'] = post.get('replyCount', '')
            row['author_did'] = author.get('did') or row['author_did']
            row['author_display_name'] = author.get('displayName', '') or row['author_display_name']
            row['author_bio'] = author.get('description', '') or row['author_bio']
            row['author_avatar_url'] = author.get('avatar', '') or row['author_avatar_url']
            row['author_verified_handle'] = author.get('handle', '') or row['author_verified_handle']
            row['api_full_text_verified'] = 'yes'
            row['api_status'] = 'retrieved'
        print(f'Processed {sum(r["api_status"] != "" for r in rows)}/{len(rows)} post records')
        time.sleep(0.25)

    out = ROOT / 'data_enriched.csv'
    with out.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row['api_status'] for row in rows)
    print('\nFinished:', out.name)
    print('Records:', len(rows))
    for status, count in counts.items():
        print('  ', status, count)
    print('Verified full post texts:', sum(row['api_full_text_verified'] == 'yes' for row in rows))
    print('Ground truth labels: NOT automatically assigned; manual review required')
    if counts.get('request_failed', 0):
        print('\nIf every request failed, check browser access to https://public.api.bsky.app or network/DNS settings.')

if __name__ == '__main__':
    main()
