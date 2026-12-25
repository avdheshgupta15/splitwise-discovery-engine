# Split expense discovery engine
Chosen product: Splitwise. Sources: App Store India and Play Store reviews only.
Run in order from this folder:
1. `python3 pipeline/collect.py data/raw.json` (needs itunes.apple.com)
2. `python3 pipeline/filter.py data/raw.json data/candidates.json`, then posts get an `n` number in a fixed order
   Play Store: `python3 pipeline/parse_play.py <pasted file> <pasted 3-star block> data/play_raw.json` then `python3 pipeline/label_play.py data/play_raw.json data/play_labelled.json`. Reviews were copied by hand; nothing is collected from Google.
3. `python3 pipeline/label.py data/candidates.json data/labelled.json` (stores Claude's labels, tied to those `n` numbers; new data needs new labels)
4. `python3 pipeline/analyze.py data/labelled.json data/raw.json pipeline/codebook.json data/results.json`
   `pipeline/questions.py` holds which reviews answer each of the nine research questions; build.py reads it.
   Reddit: `python3 pipeline/reddit.py` turns reddit/reddit-15-exact-words-original.xlsx into data/reddit.json and holds what Reddit adds to each question. Reddit is never counted in percentages or scores. The 22-summary file is not used.
5. `python3 pipeline/build.py data/labelled.json data/results.json pipeline/codebook.json pipeline/template.html discovery-engine.html`


`pipeline/relabel.json` holds the corrections made after the first hand check (old and new label); analyze.py applies them. `data/hand_labels.json` holds all three hand checks; `data/round2.json` and `data/round3.json` hold the reviews drawn for checks two and three.


## Public copy (Vercel, OpenAI chat)
After `build.py`, run `python3 pipeline/public.py`. It writes `public-version/` and `splitwise-engine-for-vercel.zip`.
`api/ask.js` is the only file that talks to OpenAI. The key is the `OPENAI_API_KEY` setting on Vercel and is never in a file. Optional: `OPENAI_MODEL` (default `gpt-6-luna`).

## What is left out
`data/raw.json` here has no review text, and `candidates.json` and `play_raw.json` are left out, because the labelled files already hold every review that was read. So steps 1 to 3 rebuild from fresh data, and step 4 onward runs as it is. No usernames were stored. Student project, not affiliated with Splitwise. Reviews belong to the people who wrote them.
