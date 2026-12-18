#!/usr/bin/env python3
"""Regression tests for the funding-detection guards in refresh.py.

Every case in REJECT_CASES is a headline that caused a REAL bad update
in production. Every case in ACCEPT_CASES is a headline that MUST still
produce a funding signal — a guard that blocks these is a regression
that silently stops tracking real raises.

Run:  python3 build/test_funding_guards.py
Exit code 0 = all pass.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from refresh import (detect_funding_info, is_unclosed_round_headline,  # noqa: E402
                   is_funding_headline)


# --- Headlines that produced WRONG updates. Guard must reject them. ------
REJECT_CASES = [
    # 2026-11-03: set Decart post_money to $7B (Amazon acquisition price,
    # not a funding round). Re-triggered 2026-11-06 and 2026-11-09.
    ('Decart', 'Amazon in Talks to Buy AI Startup Decart for Around $7 Billion'),
    ('Decart', 'Amazon emerges as potential buyer of Israeli AI startup Decart at $7 billion'),
    ('Decart', 'Amazon nears $7 billion deal for Israeli AI start-up Decart'),
    ('Decart', "Amazon in talks to buy Israel's Decart at $7b valuation - report"),
    ('Decart', 'Why Amazon might pay billions for Decart, a 3-year-old AI startup that hasn\u2019t disclosed its revenue'),
    ('Decart', 'Amazon Stock Price Forecast: Proposed $7 Billion Decart Acquisition Could Push Shares to $300'),

    # 2026-11-06: set xAI amount_usd to $45B — that was SPACEX's deal,
    # not an xAI raise (xAI was acquired by SpaceX in Feb 2026).
    ('xAI', 'SpaceX (SPCX) Lands $45 Billion AI Deal And Moves To Merge xAI'),

    # 2026-09-15: set ElevenLabs latest_round to "Series A" — the raise
    # was AIUC's; ElevenLabs was only listed as a customer.
    ('ElevenLabs', 'AIUC Raises $40M Series A to Audit AI Agents, Signs Cursor, Lovable, Harvey and ElevenLabs'),

    # In-talks raises must not be counted as closed rounds.
    ('OpenAI', 'OpenAI mulls funding round at $1.2 trillion valuation ahead of IPO'),
    ('Anthropic', 'Nvidia Is Weighing a $10 Billion Stake in Anthropic\u2019s IPO'),
    ('Anthropic', 'Anthropic and Nscale in talks for second multibillion-dollar deal'),
    ('Zhipu AI', 'Zhipu AI\'s market capitalization has hit a new low, falling back to HK$300 billion'),
]


# --- Real funding headlines. Guard must NOT block them. -------------------
ACCEPT_CASES = [
    # (company, headline, expected_amount_usd_or_None, expected_valuation_usd_or_None)
    ('Zhipu AI', "China's Zhipu AI raises $4 billion in Hong Kong share sale, source says", 4_000_000_000, None),
    ('Zhipu AI', 'Zhipu AI Secures $5 Billion Financing', 5_000_000_000, None),
    ('Manus AI', 'Manus AI Raises $500M+', 500_000_000, None),
    ('OpenAI', 'OpenAI raises $30 billion at $1.4 trillion valuation', 30_000_000_000, 1_400_000_000_000),
    ('OpenAI', 'OpenAI working on new $30B raise at $1.25T valuation ahead of IPO', 30_000_000_000, 1_250_000_000_000),
    ('Moonshot AI', 'Moonshot AI Eyes $5 Billion at $50 Billion Valuation', 5_000_000_000, 50_000_000_000),
    ('ElevenLabs', 'ElevenLabs hits $22B valuation with employee tender', None, 22_000_000_000),
    ('Decart', 'Decart raises $300M at nearly $4B valuation, led by Radical Ventures', 300_000_000, 4_000_000_000),
    ('Mistral AI', 'Mistral AI secures $600 million in new funding round', 600_000_000, None),
    ('Mistral AI', 'Mistral AI in talks on a $1.7 billion round at $13 billion valuation',
     1_700_000_000, 13_000_000_000),
    ('ElevenLabs', 'ElevenLabs raised $500 million in Series D', 500_000_000, None),
    ('Prometheus', 'Jeff Bezos Prometheus AI startup raises $12 billion Series B', 12_000_000_000, None),
    ('Cursor / Anysphere', 'Anysphere raises $200 million Series E', 200_000_000, None),
    ('Cohere', 'Cohere raises $800 million in Series D', 800_000_000, None),
    ('Sakana AI', 'Sakana AI closes $200 million Series B', 200_000_000, None),
    ('Databricks', 'Databricks raises $5 billion in strategic round', 5_000_000_000, None),
    ('Cognition AI', 'Cognition raises $2 billion Series E', 2_000_000_000, None),
    ('Periodic Labs', 'Periodic Labs Launches with $300M Seed Round', 300_000_000, None),
    ('Enigma AI Labs', 'Enigma Raises $71 Million seed round', 71_000_000, None),
    ('Deepgram', 'Deepgram raises $130 million Series C extension', 130_000_000, None),
    ('Thinking Machine Labs', 'Thinking Machine Labs raises $2 billion seed round', 2_000_000_000, None),
    ('Safe Superintelligence', 'Safe Superintelligence raises $5 billion from Nvidia', 5_000_000_000, None),
    ('StepFun', 'StepFun closes $2.5 billion funding round for HK IPO', 2_500_000_000, None),
]


# --- Unclosed-round guard --------------------------------------------------
# Production incident 2026-11-23: Bloomberg reported "Cognition in Talks for
# $75 Billion Value With New Funding ... considering raising $2 billion or
# more ... terms could still change". The detector read the $75B as a
# valuation and overwrote Cognition's CONFIRMED $48B September Series E
# valuation with a price nobody had agreed to.
#
# These headlines describe PROPOSALS. They must be surfaced as news but
# must never move amount_usd / post_money_valuation_usd.
UNCLOSED_CASES = [
    'Cognition AI reportedly seeks $2bn funding at $75bn valuation - Verdict',
    'Cognition AI seeks to raise $2 billion at a $75 billion valuation',
    'Potential Cognition AI Round Would Raise $2B-Plus at $75B Valuation',
    'Cognition AI discusses funding round at $75 billion valuation',
    'Cognition AI in talks to be valued at $75 billion in latest funding round',
    'Sakana AI plans IPO as early as fall next year; weighs dual listing',
    "Sakana AI gears up for one of Japan's biggest startup IPOs",
    '"I would not be surprised if Anthropic\'s market cap reached $5 trillion"',
    'Zhipu AI (ZHIPU) Pre-IPO Price Prediction: Buyers still have the edge',
    'Nova AI is considering raising $500 million for its Series B',
    'Mistral AI in talks on a $1.7 billion round at $13 billion valuation',
    # Moonshot's Series G: "Eyes $5 Billion at $50 Billion" was a PRE-IPO
    # target with a $50B pre-money; the dashboard's headline numbers come
    # from the closed Series F ($35B post-money), so the Series G proposal
    # must never overwrite them.
    'Moonshot AI Eyes $5 Billion at $50 Billion Valuation',
]

# ...but a CONFIRMED round must never be mistaken for a proposal.
CLOSED_ROUND_CASES = [
    'Cognition AI raises $2 billion at $48 billion valuation - Reuters',
    'Cognition AI Raises $1 Billion as Devin Starts Writing Most of Its Own Code',
    'ElevenLabs Raises $500M Series D at $11B Valuation',
    'Anthropic raised $3.5 billion at a $61.5 billion valuation',
    'StepFun closes $2.5 billion funding round for HK IPO',
    'Cursor maker Anysphere lands $900M round at $9.9B valuation',
    'Mistral AI secures $600 million in new funding round',
    'Manus AI confirmed $500M round after Meta unwind',
    # "working on a round" = round UNDER WAY, not a pure negotiation.
    'OpenAI working on new $30B raise at $1.25T valuation ahead of IPO',
]


# 2026-12-02: a raise by someone else that merely landed in our feed was
# credited to Periodic Labs (Jeff Dean is an ANGEL INVESTOR in Periodic
# Labs, not its founder). The generic word 'labs' matched 'AI Scientist',
# and the headline never named Periodic Labs at all. Two guards:
#   (a) generic tokens ('labs', 'research') only match inside their full
#       company phrase;
#   (b) a funding headline must actually MENTION the tracked company.
NO_MENTION_CASES = [
    ('Periodic Labs', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('A21 Labs', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('Causal Labs', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('Enigma AI Labs', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('Thinking Machine Labs', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('Microsoft Research Asia (MSRA)', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('OpenMind Research Institute', 'Ex-Google AI Scientist Jeff Dean Raises $1.2 Billion for Startup'),
    ('Periodic Labs', 'A new AI Labs Raises $500 Million for a robotics startup'),
]

# 2026-12-05: a THIRD PARTY raise was credited to our companies.
# 'Daily Digest: S.F. AI startup Baseten raises $3 billion, Anthropic,
# OpenAI face EU probes' was read as a $3B raise by Anthropic and
# OpenAI. The old third-party rule required a participant marker
# ('signs', 'and ', ...) between the raise verb and our name; this
# headline used a bare comma list, so the guard let it through. The
# 10% threshold hid it only because both companies already had much
# larger rounds - a smaller tracked company would have been corrupted.
THIRD_PARTY_BARE_LIST_CASES = [
    ('Anthropic', 'Daily Digest: S.F. AI startup Baseten raises $3 billion, Anthropic, OpenAI face EU probes'),
    ('OpenAI', 'Daily Digest: S.F. AI startup Baseten raises $3 billion, Anthropic, OpenAI face EU probes'),
    ('Cohere', 'HIVE Digital secures $129 million loan to build Cohere AI cluster'),
    ('Cohere', 'HIVE Digital Technologies secures $129 million loan for Cohere AI cluster - Yahoo Finance'),
]

# 2026-12-18: our company named as a MODIFIER of someone else's round.
# 'Snowflake competitor Databricks reaches $236B valuation with new $4B
# fundraising' carries Databricks' real Dec 16 round. Snowflake is named
# only as the yardstick ('competitor'), yet the detector read $4B / $236B
# as a SNOWFLAKE round and overwrote Snowflake's public-company record with
# a private company's valuation. The old third-party rule could not catch
# it: it keys on a raise verb immediately followed by a dollar sign
# ('raises $'), and this headline has no raise verb at all.
MODIFIER_THIRD_PARTY_CASES = [
    ('Snowflake', 'Snowflake competitor Databricks reaches $236B valuation with new $4B fundraising'),
    ('Snowflake', 'Databricks rival overtakes Snowflake as $4B raise closes'),
    ('OpenAI', 'OpenAI competitor Anthropic reaches $200B valuation with new $10B fundraising'),
    ('Anthropic', 'Anthropic rival OpenAI raises $10B at $200B valuation'),
    ('Anthropic', 'OpenAI versus Anthropic: OpenAI raises $30B at $300B'),
]


# The flip side: a modifier must NOT block our OWN round. 'Cohere peer
# raises $100M Series B' names no second company - 'peer' is loose
# wording and the round is Cohere's. Same for 'Snowflake competitor?
# No - Snowflake raises $2B'.
MODIFIER_OWN_ROUND_CASES = [
    ('Cohere', 'Cohere peer raises $100M Series B'),
    ('Snowflake', 'Snowflake competitor? No - Snowflake raises $2B'),
    ('Databricks', 'Databricks raises $4 billion'),
    ('Snowflake', 'Snowflake raises $1B at $50B valuation'),
]


# 2026-12-17: DEBT is not equity. Mistral's Dec 15, 2026 EUR 229M
# Les Ulis compute financing is a six-BANK LOAN with a EUR 114.5M French
# state guarantee - no shares issued, no new valuation. Every outlet
# called it 'funding' and detect_funding_info() parsed the EUR 229M as
# an equity amount, so only an accidental signal miss kept it out of
# the headline numbers. is_funding_headline() now rejects any headline
# naming a debt instrument outright.
DEBT_CASES = [
    ('Mistral AI', 'Mistral AI secures €229m in state-backed debt funding - Data Center Dynamics'),
    ('Mistral AI', 'Mistral AI secures €229M financing for Les Ulis computing capacity - Techerati'),
    ('Mistral AI', 'France Backs €229M Loan For Mistral AI Computing Facility - Arise News'),
    ('Mistral AI', 'Mistral AI Secures €229 Million in Funding With French State Support - www.journaldunet.com'),
    ('Mistral AI', 'Mistral raises €229M in state-backed debt for AI compute near Paris'),
    ('Mistral AI', 'Mistral AI borrows €229M to grow French compute at Les Ulis'),
    ('Cohere', 'HIVE Digital secures $129 million loan for Cohere AI cluster'),
]


# ...but our OWN raise must still be detected, including when the
# headline mentions other companies alongside us.
OWN_RAISE_WITH_OTHERS_CASES = [
    ('Anthropic', 'Anthropic raises $3 billion at $10 billion valuation', 3e9),
    # 2026-12-15: the round-name regex captured 'Series E funding' from
    # the phrase 'in Series E funding round', overwriting the canonical
    # 'Series E' label on Cognition AI. The round NAME must be normalised
    # to 'Series X' regardless of the surrounding words.
    ('Cognition AI', 'Cognition AI raises $2B at $48B valuation in Series E funding round (NVDA:NASDAQ) - Seeking Alpha', 2e9),
    # 2026-12-16: Databricks' '$4B fundraising' phrasing had no raise verb,
    # so the amount matched nothing, and 'Hits $236 Billion Valuation With New'
    # Investment' was filtered out by is_funding_headline() before detection
    # ever ran. Both are now handled.
    ('Databricks', 'Snowflake competitor Databricks reaches $236B valuation with new $4B fundraising', 4e9),
    ('OpenAI', 'OpenAI raises $3 billion at $10 billion valuation', 3e9),
    ('Cognition AI', 'Cognition AI raises $3B at $78B valuation', 3e9),
    ('Mistral AI', 'Mistral AI secures $600 million in new funding round', 600e6),
]

# 2026-12-10: euro-denominated rounds were STRUCTURALLY INVISIBLE. Every
# amount/valuation regex required a literal '$', so "Mistral AI Raises EUR
# 3B" and "3 billion euros" matched nothing at all. Mistral's real
# Sept 8, 2026 Series D (EUR 3B at >EUR 21B, led by Samsung) had been
# missing from the dashboard for three months. The currency symbol is
# now captured and converted at an approximate FX rate.
EUR_ROUND_CASES = [
    ('Mistral AI', 'Mistral AI Raises EUR 3B at EUR 21B post-money valuation', 3.48e9),
    ('Mistral AI', 'Mistral AI raises EUR 3B Series D', 3.48e9),
    ('Deepgram', 'Deepgram raises EUR 100M Series B', 116e6),
]

# ...but a euro amount must never be read as a dollar amount.
EUR_NOT_DOLLAR_CASES = [
    ('Mistral AI', 'Mistral AI Raises EUR 3B at EUR 21B post-money valuation', 3.0e9),
    ('Deepgram', 'Deepgram raises EUR 100M Series B', 100e6),
]

# ...but a real raise that DOES name the company must still be detected,
# including companies whose names contain a generic word.
NAMED_MENTION_CASES = [
    ('Periodic Labs', 'Periodic Labs Raises $300 Million Seed Round', 300e6),
    ('A21 Labs', 'AI21 Labs Raises $100M Series B', 100e6),
    ('Causal Labs', 'Causal Labs Raises $50M', 50e6),
    ('Enigma AI Labs', 'Enigma AI Labs Raises $71 Million', 71e6),
    ('Thinking Machine Labs', 'Thinking Machine Labs Raises $2 Billion at $12B Valuation', 2e9),
    ('Microsoft Research Asia (MSRA)', 'Microsoft Research Asia (MSRA) Raises $100M', 100e6),
    ('OpenMind Research Institute', 'OpenMind Research Institute Raises $60M', 60e6),
]


# The WSJ headline carries a VALUATION but no AMOUNT (the $4B figure came from a
# different headline). It must still be recognised as a funding headline so the
# valuation is not silently dropped.
VALUATION_ONLY_CASES = [
    ('Databricks', 'Exclusive | Databricks Hits $236 Billion Valuation With New Investment - WSJ', 236e9),
    ('Databricks', 'Snowflake competitor Databricks reaches $236B valuation with new $4B fundraising', 236e9),
]


def main():
    failures = []

    print('=' * 72)
    print('UNCLOSED ROUND CASES (must NOT change headline funding)')
    print('=' * 72)
    for headline in UNCLOSED_CASES:
        if is_unclosed_round_headline(headline):
            print(f'  PASS  {headline[:66]}')
        else:
            print(f'  FAIL  {headline[:66]}')
            print('        -> treated as a CLOSED round (would corrupt funding!)')
            failures.append(('UNCLOSED', headline, 'treated as closed'))

    print()
    print('=' * 72)
    print('CLOSED ROUND CASES (must NOT be flagged as unclosed)')
    print('=' * 72)
    for headline in CLOSED_ROUND_CASES:
        if not is_unclosed_round_headline(headline):
            print(f'  PASS  {headline[:66]}')
        else:
            print(f'  FAIL  {headline[:66]}')
            print('        -> wrongly flagged as unclosed (regression!)')
            failures.append(('CLOSED', headline, 'wrongly flagged unclosed'))

    print('=' * 72)
    print('NO-MENTION CASES (headline never names the tracked company)')
    print('=' * 72)
    for comp, headline in NO_MENTION_CASES:
        info = detect_funding_info(headline, comp)
        if info is None:
            print(f'  PASS  {comp:24s} {headline[:40]}')
        else:
            print(f'  FAIL  {comp:24s} {headline[:40]}')
            print(f'        -> wrongly detected {info}')
            failures.append(('NO-MENTION', headline, str(info)))

    print()
    print('=' * 72)
    print('NAMED-MENTION CASES (real raises must still be detected)')
    print('=' * 72)
    for comp, headline, want_amt in NAMED_MENTION_CASES:
        info = detect_funding_info(headline, comp)
        got = (info or {}).get('amount_usd')
        if got is not None and abs(got - want_amt) < 1:
            print(f'  PASS  {comp:24s} amt=${got/1e6:.0f}M')
        else:
            print(f'  FAIL  {comp:24s} expected ${want_amt/1e6:.0f}M got {info}')
            failures.append(('NAMED-MENTION', headline, str(info)))

    print()
    print('=' * 72)
    print('MODIFIER THIRD-PARTY CASES (our name is only a reference)')
    print('=' * 72)
    for comp, headline in MODIFIER_THIRD_PARTY_CASES:
        info = detect_funding_info(headline, comp)
        if info is None:
            print(f'  PASS  {comp:24s} {headline[:40]}')
        else:
            print(f'  FAIL  {comp:24s} {headline[:40]}')
            print(f'        -> wrongly detected {info}')
            failures.append(('MODIFIER', headline, str(info)))

    print()
    print('=' * 72)
    print('MODIFIER OWN-ROUND CASES (a modifier must not block our raise)')
    print('=' * 72)
    for comp, headline in MODIFIER_OWN_ROUND_CASES:
        info = detect_funding_info(headline, comp)
        if info is not None and info.get('amount_usd'):
            print(f'  PASS  {comp:24s} amt=${info["amount_usd"]/1e6:.0f}M')
        else:
            print(f'  FAIL  {comp:24s} {headline[:40]}')
            print(f'        -> missed the round (got {info})')
            failures.append(('MODIFIER-OWN', headline, str(info)))

    print()
    print('=' * 72)
    print('DEBT CASES (a loan is not an equity round)')
    print('=' * 72)
    for comp, headline in DEBT_CASES:
        info = detect_funding_info(headline, comp)
        if info is None or not is_funding_headline(headline):
            print(f'  PASS  {comp:24s} {headline[:40]}')
        else:
            print(f'  FAIL  {comp:24s} {headline[:40]}')
            print(f'        -> wrongly detected {info}')
            failures.append(('DEBT', headline, str(info)))

    print()
    print('=' * 72)
    print('THIRD-PARTY BARE-LIST CASES (someone else raised the money)')
    print('=' * 72)
    for comp, headline in THIRD_PARTY_BARE_LIST_CASES:
        info = detect_funding_info(headline, comp)
        if info is None:
            print(f'  PASS  {comp:24s} {headline[:40]}')
        else:
            print(f'  FAIL  {comp:24s} {headline[:40]}')
            print(f'        -> wrongly detected {info}')
            failures.append(('THIRD-PARTY', headline, str(info)))

    print()
    print('=' * 72)
    print('OWN-RAISE-WITH-OTHERS CASES (our raise must still be detected)')
    print('=' * 72)
    for comp, headline, want_amt in OWN_RAISE_WITH_OTHERS_CASES:
        info = detect_funding_info(headline, comp)
        got = (info or {}).get('amount_usd')
        if got is not None and abs(got - want_amt) < 1:
            print(f'  PASS  {comp:24s} amt=${got/1e6:.0f}M')
        else:
            print(f'  FAIL  {comp:24s} expected ${want_amt/1e6:.0f}M got {info}')
            failures.append(('OWN-RAISE', headline, str(info)))

    print()
    print('=' * 72)
    print('EUR ROUND CASES (non-USD rounds must be detected)')
    print('=' * 72)
    for comp, headline, want_amt in EUR_ROUND_CASES:
        info = detect_funding_info(headline, comp)
        got = (info or {}).get('amount_usd')
        if got is not None and abs(got - want_amt) < 5e6:
            print(f'  PASS  {comp:24s} amt=${got/1e9:.2f}B')
        else:
            print(f'  FAIL  {comp:24s} expected ~${want_amt/1e9:.2f}B got {info}')
            failures.append(('EUR', headline, str(info)))

    print()
    print('=' * 72)
    print('EUR-NOT-DOLLAR CASES (euro must not be read as dollars)')
    print('=' * 72)
    for comp, headline, wrong_amt in EUR_NOT_DOLLAR_CASES:
        info = detect_funding_info(headline, comp)
        got = (info or {}).get('amount_usd')
        if got is not None and abs(got - wrong_amt) < 5e6:
            print(f'  FAIL  {comp:24s} euro read as ${got/1e9:.2f}B (no FX applied)')
            failures.append(('EUR-NO-FX', headline, str(info)))
        else:
            print(f'  PASS  {comp:24s} converted correctly')

    print()
    print('=' * 72)
    print('VALUATION-ONLY CASES (valuation must be detected without an amount)')
    print('=' * 72)
    for comp, headline, want_val in VALUATION_ONLY_CASES:
        info = detect_funding_info(headline, comp)
        got = (info or {}).get('valuation_usd')
        if got is not None and abs(got - want_val) < 1:
            print(f'  PASS  {comp:24s} val=${got/1e9:.0f}B')
        else:
            print(f'  FAIL  {comp:24s} expected ${want_val/1e9:.0f}B got {info}')
            failures.append(('VALUATION-ONLY', headline, str(info)))

    print()
    print('=' * 72)
    print('REJECT CASES (guard must block)')
    print('=' * 72)
    for comp, headline in REJECT_CASES:
        info = detect_funding_info(headline, comp)
        if info is None:
            print(f'  PASS  {comp:20} {headline[:60]}')
        else:
            print(f'  FAIL  {comp:20} {headline[:60]}')
            print(f'        -> got {info}')
            failures.append((comp, headline, info))

    print()
    print('=' * 72)
    print('ACCEPT CASES (guard must not block)')
    print('=' * 72)
    for comp, headline, exp_amt, exp_val in ACCEPT_CASES:
        info = detect_funding_info(headline, comp)
        if info is None:
            print(f'  FAIL  {comp:20} {headline[:60]}')
            print(f'        -> nothing detected (regression!)')
            failures.append((comp, headline, 'MISSED'))
            continue
        amt = info.get('amount_usd')
        val = info.get('valuation_usd')
        ok = True
        if exp_amt is not None and amt != exp_amt:
            ok = False
        if exp_val is not None and val != exp_val:
            ok = False
        if ok:
            print(f'  PASS  {comp:20} amt=${(amt or 0)/1e6:.0f}M val=${(val or 0)/1e9:.1f}B')
        else:
            print(f'  FAIL  {comp:20} {headline[:60]}')
            print(f'        -> got amt={amt} val={val}; want amt={exp_amt} val={exp_val}')
            failures.append((comp, headline, (amt, val)))

    print()
    print('=' * 72)
    if failures:
        print(f'{len(failures)} FAILURE(S)')
        for f in failures:
            print(f'  - {f[0]}: {f[1][:70]}')
        return 1
    total = (len(REJECT_CASES) + len(ACCEPT_CASES) + len(UNCLOSED_CASES)
             + len(CLOSED_ROUND_CASES) + len(NO_MENTION_CASES)
             + len(THIRD_PARTY_BARE_LIST_CASES)
             + len(EUR_ROUND_CASES) + len(EUR_NOT_DOLLAR_CASES)
             + len(VALUATION_ONLY_CASES)
             + len(OWN_RAISE_WITH_OTHERS_CASES)
             + len(DEBT_CASES)
             + len(MODIFIER_THIRD_PARTY_CASES)
             + len(MODIFIER_OWN_ROUND_CASES)
             + len(NAMED_MENTION_CASES))
    print(f'ALL {total} CASES PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
