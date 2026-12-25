"""Step 4c: Reddit comments, kept apart from the store reviews. They have no star rating and are a hand-sized sample, so they are never
counted in any percentage, score or review count. Input: the workbook the student collected (exact words and links). Output: data/reddit.json.
Q lists which research questions each comment helps with (Claude's reading). NOTE is what Reddit adds to a question, with exact quotes."""
import json, openpyxl
Q = {1:[1,3,5], 2:[3,7], 3:[3,5,7], 4:[3,5,7], 5:[3,5], 6:[3,7], 7:[2,6,7], 8:[6,7], 9:[3,5,7,8], 10:[8], 11:[2,8], 12:[4], 13:[4,8], 14:[3,4,8], 15:[1,8]}
NOTE = {
 1: ("One group of friends uses Splitwise for every split, and one couple has used it since they started dating.", [(15, "It might seem very transactional from outside but it works the best for us.")]),
 2: ("Cash spends are forgotten before anyone adds them, and in one flat a new entry makes others bring up old ones.", [(11, "nobody remembers by the end"), (7, "the other flatmates will dig out some previous old expense which everybody seems to have forgotten")]),
 3: ("Paying back takes anything from minutes to more than a year. In one story, nudges through the app did not work but a personal message with a reason did. One couple settles at every month end.", [(1, "Most of my friends pay back in few weeks, few in months."), (2, "Got the money back within few mins."), (5, "Sometimes I forget to pay for a day or so")]),
 4: ("One person moved to groups in Google Pay. One travel group collects money first and refunds what is left, so nobody has to settle later.", [(12, "Switched from splitwise to gpay."), (13, "give individual contri to one person")]),
 5: ("Three people say they are the one who usually pays. One person, unlike any store reviewer, admits to paying late.", [(1, "I am a kind of person who generally gets forward to pay for the group"), (4, "i am the one who is literally UPIing everywhere"), (5, "Sometimes I forget to pay for a day or so")]),
 6: ("One home attaches the bill or sends a WhatsApp message with each spend, so that others can check it.", [(8, "attach a invoice of the spend or atleast ek WhatsApp msg daal dete hain")]),
 7: ("These are real examples of what people do. They post in the WhatsApp group, give a reason such as a card bill, or contact each friend directly after a few days. Several say that asking feels awkward or rude.", [(2, "Tried with urgency msg that I need to clear up my cc bills"), (3, "just put a message about it on our WhatsApp group"), (9, "How do I ask them without sounding rude?")]),
 8: ("Trips lose track of cash or pool money first. Couples settle by month or by income. One story is about colleagues, who had not paid for lunches for a week.", [(14, "we total everything and settle based on our agreed ratio"), (9, "they haven’t paid me since a week")])}
if __name__ == "__main__":
    s = openpyxl.load_workbook("reddit/reddit-15-exact-words-original.xlsx").worksheets[0]; out = []
    for no, src, url, date, group, _, text, note in s.iter_rows(min_row=2, values_only=True):
        assert url.startswith("https://www.reddit.com/r/")
        out.append({"n": 5000+no, "src": "Reddit, "+src.split("—")[1].strip(), "date": date, "url": url, "group": group, "text": " ".join(text.split()), "q": Q[no]})
    norm = lambda t: t.replace("'", "’")
    for q, (_, quotes) in NOTE.items():
        for no, t in quotes: assert norm(t) in norm(out[no-1]["text"]), (q, no, t); assert q in Q[no], (q, no)
    json.dump(out, open("data/reddit.json", "w"), ensure_ascii=False, indent=1); print(len(out), "comments")
