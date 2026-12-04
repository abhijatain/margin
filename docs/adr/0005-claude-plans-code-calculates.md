# 0005 Claude plans, code calculates

Status: Accepted
Date: 2026-12-03

## Context

The consultant's advice rests on numbers: why sales fell, which customers stopped coming, whether a test worked, how much to reorder. Language models are good at choosing what to look at and explaining results, but they make subtle arithmetic and statistics mistakes, and they can give different answers to the same question. Owners will act on these numbers and spend money, so the numbers must be correct, repeatable and checkable.

A typical business has 1–3 years of sales and a few hundred products: too little for deep learning or heavy AutoML, enough for classical statistics and small models.

## Decision

- All calculations, statistics, forecasts and models live in the `analytics` module as **registered analyses**: pure Python functions with typed parameters, a minimum-data check, a version number and unit tests.
- Claude reaches them through **one tool**, `run_analysis(name, params)`, plus `list_analyses`. It chooses analyses and parameters and explains results. It never computes numbers itself, writes analysis code at runtime or runs raw SQL.
- A **gate** checks that every number in Claude's reply appears in an analysis or tool result from the same conversation.
- Results are stored with the analysis version, parameters and a hash of the input, so they can be explained and reproduced.
- Forecast models must beat a naive baseline in backtests, or the baseline is shown instead.

## Consequences

- Numbers are correct, repeatable, unit-tested and traceable to data, so every number shown to an owner can be traced back to its data.
- Analyses run in the worker and are cached, so AI cost and latency stay low.
- Claude can only answer questions that some analysis covers. New kinds of questions need a new analysis (a pull request), not a prompt change. The chat says so honestly and offers the closest analysis.
- The registry becomes a natural place for contributors to add value.

## Alternatives considered

- **Claude calculates from raw data in the prompt:** quickest to build. Rejected: wrong numbers, high token cost, raw customer data sent to the model.
- **Claude writes and runs code in a sandbox for every question:** most flexible. Rejected for v1.0: hard to test, results vary between runs, security and cost overhead. Reconsidered after v1.0 for Explorer AI, with results clearly marked as one-off.
- **Full AutoML on every dataset:** overkill for small data, slow, and prone to fitting noise. Reconsidered after v1.0 as an optional mode for larger businesses.
