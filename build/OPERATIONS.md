# AI Intel Dashboard — operational notes

Captured run history and hard-won rules. Newest entries at the top.

## Market-cap quoting rules (learned 2026-11-26)

**Always use the regular-session CLOSE price, never an intraday or
after-hours quote.**

On 2026-11-25 the refresh captured Snowflake at an *intraday* $258.78
(12:28 PM) instead of the $267.72 close, understating its market cap by
about $3.2B.

- Compute the cap yourself: `cap = close_price × shares_outstanding`.
- `stockanalysis.com` displays a market cap that reflects its *current*
  (often after-hours) price — do not copy that number straight into the
  dataset.
- Share counts in use: ServiceNow 1,037M · Snowflake 352.80M ·
  DataDog 361.04M · AvePoint 210.08M.
- **US market holidays close the market — but check the calendar
  carefully.** Thanksgiving 2026 fell on Thu Nov 26: US markets were
  **closed Nov 26** but the half-session **did trade** (Nov 25 was the
  last full close, Nov 27 was the first full session back). Do not
  assume "yesterday was a holiday so the print is stale" — confirm by
  reading the close date on the quote page, and cross-check with the
  `/history/` page when the summary page looks stale.
- **The stockanalysis.com summary page can serve a stale intraday read.**
  On 2026-11-27 the summary page for ServiceNow still showed the prior
  session's close while its `/history/` page had the correct Nov 27
  close. When the summary page and a second ticker disagree, trust
  `/history/` and re-read with an explicit "is the most recent close
  Nov 27?" question.
- **Label the note with the actual trading date** of the close you used
  (e.g. "Nov 27 close"), so a reader can tell a stale print from a
  current one.
- **Weekends and holidays produce no new print.** On Sat 2026-11-28 all
  four caps were unchanged from the Fri Nov 27 close. That is correct
  behaviour — refresh the note label, don't invent a new number, and
  don't treat "no change" as a failed run.
- **The refresh usually runs BEFORE the US close.** The cron fires in
  the Shanghai morning, which is the previous US evening. On 2026-11-30
  the quote pages were live intraday (ServiceNow $91.04 at 2:35 PM EST)
  while the correct close was $90.99. **Always read the close from the
  `/history/` page**, which gives the settled daily close, rather than
  the summary page's "current" price. If the session is still open,
  wait for 4:00 PM EST (21:00 UTC in winter) before reading.

## Funding semantics

Only a **confirmed, closed round** may update `amount_usd` or
`post_money_valuation_usd`. Everything else is documented in the
`source_note` only.

Guards live in `refresh.py` and are covered by `test_funding_guards.py`:

| Guard | Rejects |
|---|---|
| `_money_belongs_to_someone_else()` | acquisition prices, merge/partner deals, third-party raises |
| `is_unclosed_round_headline()` | "in talks", "seeks", "would raise", "pre-IPO price prediction" |
| `_company_mention_patterns()` | generic name tokens ('labs', 'research') used standalone instead of inside the full company phrase |
| company-mention requirement | funding headlines that never name the tracked company |

`is_unclosed_round_headline()` has two important nuances:

- **"working on a round" = under way**, not unclosed. A round may already
  have a confirmed first close (OpenAI's $1.25T in-progress round relies
  on this). The 10% threshold still applies.
- **"Eyes $X at $Y" IS unclosed.** Moonshot's Series G "$50B pre-money
  target" was a proposal; the headline numbers come from its closed
  $35B Series F.

Unclosed rounds are still surfaced as news and printed in the run output
as `⚠ N unclosed round(s) surfaced — headline funding NOT changed:`.

## Feed behaviour

- **Google News** 429s frequently. It auto-disables after 3 consecutive
  failures; the run continues on the remaining feeds.
- **36kr** had a persistent XML parse failure ("not well-formed
  (invalid token): line 10, column 168") for 7 consecutive days through
  Nov 24, then went clean on Nov 25 and Nov 26. If it returns, the
  failure is in the feed payload, not the parser — check the raw
  response before assuming a code bug.
- **SEC EDGAR** returns sporadic HTTP 500s. These are transient and
  server-side; no data is lost because previously-fetched filings stay
  in the dataset.

## Known recurring hazards

- **Do not hand-patch `source_note` with regex.** The text contains
  decimal points inside dollar amounts (`$16.43`, `$3.48B`) and
  semicolons inside parentheses (`(Nov 11; $295.86 close)`). Naive
  patterns truncate numbers or orphan fragments. Use
  `note_helpers.update_market_cap_note()` instead — it is
  parenthesis-aware and number-aware.
- **`sys.path.insert(0, 'build')` is required** before importing
  `compute_stats` from an ad-hoc script, or the import fails and
  `stats.json` silently goes stale.
- **Verify the live site with a direct `curl`**, not a long `sleep`
  chained in front of it — the chained form exceeds the command time
  limit and gets backgrounded.

## Verification checklist before pushing

1. `python3 build/test_funding_guards.py` → all cases pass
2. `python3 build/note_helpers.py` → all self-tests pass
3. Dataset integrity: no `$$`, balanced `**`, exactly one
   `market cap ~$` per public-company note, no dangling `=>.`/`⇒.`,
   intro/product present, ≤10 news items per company
4. Spot-check protected funding values are unchanged
   (Cognition $48B, ElevenLabs $22B, Moonshot $35B, Periodic Labs $7.5B)
5. After push, confirm the live `stats.json` `last_updated` matches
   today and the market caps match

### Company-mention requirement (added 2026-12-02)

A funding headline must actually NAME the tracked company. Production
incident: 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for
Startup' was credited to Periodic Labs ($300M -> $1.2B). Jeff Dean is
an angel investor IN Periodic Labs, not its founder, and the headline
never mentioned Periodic Labs at all.

Two guards fix this:

1. `_company_token_variants()` splits a name into words, so 'Periodic
   Labs' produced the bare token 'labs', which matched 'AI Scientist'.
   `_company_mention_patterns()` now treats generic words (labs,
   research, ai, systems, ...) as matching ONLY inside the full company
   phrase. Distinctive tokens (periodic, a21) still match alone.
2. `detect_funding_info()` returns None when the headline contains no
   company mention at all.

Affected companies with generic name tokens: A21 Labs, Advanced
Machine Intelligence (AMI), Causal Labs, Enigma AI Labs, Microsoft
Research Asia (MSRA), OpenMind Research Institute, Periodic Labs,
Thinking Machine Labs.

### Stale intraday snapshots on the quote pages (2026-12-04)

The `/history/` and summary pages on stockanalysis.com can serve a
MID-SESSION snapshot even after the close. On 2026-12-04 the Dec 4
rows were stamped '3:08 PM EST - Market open' (2:57-3:31 PM on the
other tickers) while the actual clock was 18:02 ET - an hour past
the 4:00 PM close. The intraday values were wrong:

| Ticker | stale intraday | settled close (Yahoo 4:00 PM) |
|---|---|---|
| NOW | $85.29 | $84.46 |
| SNOW | $291.08 | $293.19 |
| DDOG | $182.83 | $186.54 |
| AVPT | $18.76 | $18.73 |

Using the intraday numbers would have understated ServiceNow by
~$860M and DataDog by ~$1.3B.

RULES:

1. Always read the page's own quote timestamp / market-status stamp.
   If it says 'Market open', the last row is NOT a close.
2. Cross-check the settled close against a second source reporting an
   explicit 'At close: 4:00 PM ET' price (Yahoo Finance quote pages
   work well: ask for 'At close' and after-hours separately).
3. A close for day N is only final once the NEXT session's data has
   appeared on the history page. (Dec 2's closes were revised upward
   after settlement - see the 2026-12-03 run.)

### Third-party raise: no participant marker required (2026-12-05)

'Daily Digest: S.F. AI startup Baseten raises $3 billion, Anthropic,
OpenAI face EU probes' was read as a $3B raise by Anthropic AND
OpenAI. The guard correctly identified 'Baseten' as the raiser and
correctly knew it was not us - but then required a participant marker
('signs', 'and ', ...) between the raise verb and our name before
bailing. This headline used a bare comma list, so it slipped through.

The 10% threshold masked it (both companies already had far larger
rounds), but a smaller tracked company would have been corrupted.

RULE: if the raiser is definitively a different company and our
company appears ANYWHERE after the raise verb, the money is not ours.
No participant marker needed.

### Feed fallbacks (2026-12-09)

Google News 429s repeatedly and auto-disables after 3 consecutive
failures. On 2026-12-07 that cost a third of the feed; on
2026-12-09 both the en and zh feeds failed and only 4 of 40
companies picked up news.

1. BING NEWS RSS IS NOW A FALLBACK. When Google News is disabled
   for the run, `fetch_bing_news()` is used instead. Bing serves the
   same wire stories. With the fallback, the 2026-12-09 run went from
   4 companies / ~4 items to 32 companies / 69 items.

2. 36kr IS SERVING A WAF CHALLENGE, NOT RSS. The feed URL returns an
   HTML page containing `__waf_verification_challenge` and obfuscated
   JS. Every 36kr path (feed, feed-newsflash, api) and every User-Agent
   returns the same page, so the block is IP/region-based, not a header
   problem - it cannot be worked around from here. `fetch_feed()` now
   detects an HTML response up front and reports
   'server returned an HTML page, not a feed' instead of a confusing
   'not well-formed (invalid token): line 10, column 168'. The Chinese
   feed therefore relies on qbitai plus Google News zh.
### Non-USD rounds were structurally invisible (2026-12-10)

Every amount/valuation regex required a literal `$`. A euro- or
sterling-denominated round matched NOTHING:

- 'Mistral AI Raises EUR 3B at EUR 21B' -> no match
- 'Mistral AI raises 3 billion euros' -> no match

Consequence: Mistral's real Series D - EUR 3B (about $3.58B) at a
post-money above EUR 21B (about $24.39B), announced Sept 8, 2026, led
by Samsung Electronics - had been MISSING from the dashboard for
three months. The dashboard still showed the Sept 2025 Series C
($1.7B at $13B).

FIX: the currency token is now captured ($, EUR, GBP, EUR-sign,
GBP-sign) and converted at an approximate FX rate (EUR 1.16,
GBP 1.35). Patterns capture the currency as an extra group, so the
detector inspects each pattern's group count rather than assuming a
fixed layout.

NOTE ON DATES: a headline can be a late write-up of an OLD round.
'Mistral AI Raises EUR 3B' appeared dated Dec 7, 2026 (Channel
Insider) but the round closed Sept 8, 2026 (TechCrunch, 7:17 AM PDT
September 8, 2026). Always verify the ANNOUNCEMENT date against the
primary source before setting `funding.date` - the write-up date is
not the round date.

### Round-name label must be canonical (2026-12-15)

The round-name regex captured the full phrase, so 'in Series E funding
round' set Cognition AI's `latest_round` to 'Series E funding' instead
of the canonical 'Series E'. The amounts were safe (the 10% threshold
rejected the older $2B/$48B figures) but the LABEL was corrupted.

RULE: `latest_round` is always 'Series X' - the surrounding words
('funding', 'round', 'extension', 'financing') are stripped. The regex
is now `\b(Series\s+[A-H])\b`.

### A funding headline need not contain a raise verb (2026-12-16)

Databricks' Dec 16, 2026 round - a closed $4B strategic round at a
$236B post-money valuation led by TPG - was invisible to the refresh
for two independent reasons:

1. `is_funding_headline()` filtered the WSJ headline 'Exclusive |
   Databricks Hits $236 Billion Valuation With New Investment - WSJ'
   out BEFORE detection ran, because it had no raise verb.
2. The headline 'Snowflake competitor Databricks reaches $236B
   valuation with new $4B fundraising' matched no amount pattern,
   because the amount is followed by a funding NOUN ('fundraising')
   rather than a raise verb.

FIX (two changes):

1. `is_funding_headline()` now also returns True when a round
   amount is followed by a funding word (fundrais*, investment(s),
   raise(s), raised, round).
2. A new amount pattern matches an amount IMMEDIATELY followed by a
   funding word: '$4B fundraising', 'new $2B investment'. The funding
   word is NON-CAPTURING so the pattern keeps the standard 3-group
   layout (currency, number, unit) that `detect_funding_info`
   inspects.

NOTE: `detect_funding_info` branches on the number of capture groups
(3 = currency+number+unit, 2 = number+unit). Never add a capturing
group to these patterns without updating that branch.

VERIFIED: Databricks' Dec 16 round was applied by hand after checking
the Databricks press release and Reuters (both dated Wednesday
Dec 16, 2026) - closed $4B at $236B post-money, TPG leading with
Clearlake, J.P. Morgan Asset Management and T. Rowe Price co-leading;
$8B revenue run-rate (+70% YoY); CEO Ali Ghodsi says the company
will go public.

### Debt is not equity (2026-12-17)

Mistral's Dec 15, 2026 EUR 229M financing for its Les Ulis compute
facility (south of Paris) is a SIX-BANK LOAN with a EUR 114.5M
French state guarantee through Bpifrance Assurance Export - the
first AI compute deal financed under the Garantie des Projets
Strategiques. No shares are issued and no new valuation is set, so
it is NOT an equity round.

The problem: every outlet called it 'funding' ('Mistral AI secures
EUR 229M financing', 'Secures EUR 229 Million in Funding With French
State Support'), and `detect_funding_info()` happily parsed the
EUR 229M as an equity amount (EUR 229M at the 1.16 FX rate =
$265.6M). It was kept out of the headline numbers only by an
ACCIDENTAL signal miss - none of those headlines happened to match
a strong funding pattern.

That is a latent trap: `detect_funding_info()` on its own would
have written a bogus EUR 229M round into Mistral's `amount_usd`,
corrupting a company whose real last round was the Sept 8, 2026
EUR 3B Series D.

FIX: `is_funding_headline()` now rejects any headline naming a
debt instrument (debt, loan, borrowing, credit facility, credit
line, bond issue, debenture, mortgage, state-backed, sovereign
guarantee, strategic projects guarantee). The guard is checked
BEFORE the amount is ever parsed.

NOTE: this is deliberately a headline-level veto, not an
amount-level one. A future equity round that merely mentions debt
('X raises $500M after repaying its loan') would also be vetoed -
that is the safe direction to err, since a false positive rewrites
the headline numbers and a false negative only delays an update.

VERIFIED against Reuters (Dec 15), Dealroom, The Next Web, Journal
du Net, Data Center Dynamics, Techerati, Linklaters and Gide.

### A MODIFIER can make our name a mere yardstick (2026-12-18)

'Snowflake competitor Databricks reaches $236B valuation with new $4B
fundraising' carries Databricks' real Dec 16 round. Snowflake is named
only as the yardstick ('Snowflake competitor'). The detector read $4B /
$236B as a SNOWFLAKE round and OVERWROTE Snowflake's public-company
record with a private company's valuation:

    Snowflake.amount_usd:              None      -> $4B
    Snowflake.post_money_valuation_usd: $100.57B -> $236B

That also inflated the dashboard's combined-valuation total. It was
caught in the same refresh run, before anything was pushed.

WHY THE EXISTING GUARD MISSED IT: the third-party rule keys on a
raise verb IMMEDIATELY followed by a dollar sign ('raises $',
'secures $'). This headline has no raise verb at all - the amount is
followed by the noun 'fundraising' - so the rule never fired.

FIX: `is_funding_headline()` was extended on 2026-12-16 to accept a
round amount followed by a funding word, which made this headline
DETECTABLE - and therefore able to corrupt a record.

The third-party guard now understands the MODIFIER pattern. A
modifier ('competitor', 'rival', 'peer', 'versus', ...) attaches to
the REFERENCE company (the one being characterised); the ROUND
belongs to the other company:

    'Snowflake competitor Databricks reaches $236B'
        modifier attaches to Snowflake -> Snowflake is the yardstick
        -> the round is Databricks'. Block Snowflake.
    'Databricks rival overtakes Snowflake'
        modifier attaches to Databricks -> Databricks is the subject
        -> the round is Databricks'. Block Snowflake.
    'Cohere peer raises $100M Series B'
        no SECOND company is named -> 'peer' is loose wording and
        the round is Cohere's. Do NOT block.

IMPLEMENTATION NOTES:

* The actor is decided by TWO signals: which company the modifier
  attaches to, and which company a round verb ('raises', 'reaches',
  'closes', ...) immediately follows. The verb window is tight (15
  chars) - 'Databricks rival overtakes Snowflake as $4B raise closes'
  has 'closes' 23 chars after Snowflake, and it is NOT attached to
  Snowflake.
* A company name in the headline may be capitalised differently from
  the lowercased text ('OpenAI' vs 'openai'), so the proper-noun
  check matches case-insensitively and only requires the first
  letter to be capital in the ORIGINAL headline.
* `_NOT_COMPANY_NAMES` lists capitalised words that are not company
  names ('Series', 'Round', 'Exclusive', 'Updates', ...). Without it
  'Cohere peer raises $100M Series B' saw 'Series' as a company.

CAUTION: this guard is deliberately conservative in the SAFE
direction. A headline where OUR name is the subject and the modifier
just adds noise ('Snowflake competitor? No - Snowflake raises $2B')
is still detected, because the round verb attaches to us.

VERIFIED: the guard suite grew 95 -> 104 cases, and Snowflake's
record was restored from the previous commit before publishing.
