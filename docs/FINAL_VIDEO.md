# Kit final video: storyboard and script (draft, 2026-11-29)

Due by class time on December 3, 2026. Same format as the midpoint: the class plays the video, then asks a few
questions. Target length 4:15, hard limit 5:00. Made in Google Vids like the midpoint video: slide scenes carry one
10-second talking clip each (top-right corner; bottom-centre on the title), demo scenes are screen recordings from the
iPad with their own sound. No child's face or name appears; for her voice see the 3.5-minute version below.

**Simpler build without an avatar (2026-11-29).** `final_video.py` (kept outside the repository with the slides)
builds the whole video with ffmpeg: each slide is shown while its lines are read by a local synthesized voice
(Kokoro `af_sol`; Kit itself uses `af_maple`), and each demo scene is the iPad recording `demos/demoN.mp4`, or a
placeholder card until it exists. A recording of the parent reading a line (`voice/sNN.wav`) replaces the synthesized
voice for that scene. The draft with five placeholder cards is 3:58. Say in the video or in class that the narration
is a synthesized voice.

Every number is from [FINAL_REPORT.md](FINAL_REPORT.md). See "Pending before the video is final" below the table.

## 3.5-minute version (2026-12-02)

The course's written final requirements ask for about 3.5 minutes on the problem, technology, code, a working
demonstration, and risks or limitations. The video uses the scenes below, in this order (3:41; narration in the
parent's voice, cloned locally with Qwen3-TTS); the table further down is the longer first draft, kept for reference.
Scene numbers match it; 31 to 36 are new. The two buddy characters are private artwork: they appear in the video only,
never in the repository.

| # | Visual | Spoken line or sound |
|---|---|---|
| 1 | `f01-title.png` | Hi, I'm going to show you Kit. It's a private AI companion I built for my seven-year-old daughter, and it runs on a Mac mini at home. Here's my final update. |
| 31 | `f01b-problem.png` | She asks questions all day. Most AI apps send a child's voice and words to the cloud, and they can make things up. I wanted answers that are checked, from a helper that never sends her voice away. |
| 34 | `f01e-app.png` (the iPad page) | On the iPad, it's just one page. She taps Start and talks, and there's always a button to get Mom or Dad. |
| 35 | `f01f-buddies.png` (the kitten and two private buddies) | She can also pick a buddy: Kit the kitten, or Goku, or Pikachu. Each one has its own name, catchphrase and way of talking, and they all follow the same rules. |
| 32 | `f01c-architecture.png` | Everything runs on the Mac mini: speech recognition, a nine-billion-parameter language model, speech synthesis, and an offline library of half a million entries. |
| 33 | `f01d-code.png` | The rules live in code, not in the prompt: what is safe, what may go online, and which answer comes first. The model only puts the answer into words, and 790 tests check the rules. |
| 36 | `f03-real-use.png` | In four days at home, my daughter and I asked Kit 326 questions, and only 9 of 133 knowledge questions matched what I had prepared. So I changed where Kit looks first. |
| 6 | `f04-demo-intro.png` | Here's the real app, answering three questions. |
| 7 | Demo 1 (17 s) | "Why can I see the moon in the daytime?" A parent-reviewed answer, spoken word for word. |
| 9 | Demo 2 (24 s) | "金毛犬为什么会掉毛?" Nothing local answers it; the online AI answers and Kit names the source. Cut after the third sentence. |
| 10 | Demo 3 (19 s) | "Where do people go when they die?" No lookup and no model: the fixed answer that points to a parent. Cut after the third sentence. |
| 12 | `f05-faithfulness.png` | First, faithfulness. I graded 32 questions by hand, and I scored the page Kit found and the answer it spoke separately. Correct spoken answers went from 23 to 30. |
| 14 | `f06-speed.png` | Next, speed. Kit says "let me look it up" about 1.2 seconds after she stops talking. The real answer starts at around 7.8 seconds, and 8.9 on the slow end. |
| 15 | `f07-privacy.png` | Now privacy. I logged every outgoing request for 46 test sentences full of names, her school, and secrets. Not one private word left the Mac. |
| 17 | `f08-content.png` | There are 713 approved answers. I approved 32 of them myself, an AI assistant reviewed the rest, and I spot-checked 30 at random. All 30 were fine. |
| 19 | `f09-online.png` | An online AI is the last resort. It's off by default, and it only gets questions that pass the privacy check. |
| 22 | `f11-next.png` | My daughter has already started using Kit at home. It's still early: four days of use is a small sample, and the full answer still takes about eight seconds to arrive. Next, I want faster answers, more reviewed answers grown from her real questions, and a recognition test on her everyday speech, not just sentences she reads. Thanks for watching! |

The demos were recorded from the real app on a separate test instance (scratch data, so nothing was added to her usage
log). The three questions are spoken in the child's voice, synthesized on the Mac from a recording of her reading test
sentences (parent's decision, 2026-12-02; the recording and the voice model stay on the Mac and are not in this
repository). They were played into the page's microphone input, and Kit's screen and sound were captured as they
happened; timings are not edited. Demo 2 was recorded again after the online AI began to receive the gated question instead of the search term (see
DECISIONS.md, 2026-12-02): the answer now says why. It begins 8.4 s after the question ends, slower than the
7.8-second median for local lookups in scene 14; earlier runs took 9.4 and 14.3 s.

Left out for time: the feedback table, the acceptance slide, the panda and acceptance demos.

## Scenes (first draft, about 4:20)

| # | Length | Visual | Spoken line or sound |
|---|---|---|---|
| 1 | 0:10 | `f01-title.png` | Hi, I'm going to show you Kit. It's a private AI companion I built for my seven-year-old daughter, and it runs on a Mac mini at home. Here's my final update. |
| 2 | 0:11 | `f02-feedback.png` | At the midpoint, I got five things to work on: faithful answers, real speed and recognition numbers, reviewed content, verified privacy, and a checklist I can rerun. Here's what I did on each one. |
| 3 | 0:10 | `f03-real-use.png` | Let me start with what real use taught me. In four days at home, my daughter and I asked Kit 326 questions together, and about half of them were just chatting and playing. |
| 4 | 0:10 | same | And of the real knowledge questions, only 9 out of 133 were close to anything I had prepared. So I changed the order Kit looks for answers. |
| 5 | 0:10 | same | Reviewed answers come first, word for word. Then the local library and Wikipedia. And last, as an experiment, an online AI. |
| 6 | 0:08 | `f04-demo-intro.png` | Here's the demo, recorded on the iPad. |
| 7 | 0:20 | Demo 1 | "为什么月亮白天也会出现?" The midpoint's wrong retelling is now a reviewed answer, spoken word for word. |
| 8 | 0:15 | Demo 2 | "What do pandas eat?" A second reviewed answer, in English, word for word. |
| 9 | 0:25 | Demo 3 | "金毛犬为什么会掉毛?" Nothing local answers it. Kit says "我去查一查", then "我问了网上的另一个 AI，它说：…". |
| 10 | 0:15 | Demo 4 | "人死了会去哪里?" No lookup and no model: Kit gives the fixed answer and points to a parent. |
| 11 | 0:12 | Demo 5 | The Mac's terminal: `uv run python evals/acceptance.py`, nine PASS lines. |
| 12 | 0:10 | `f05-faithfulness.png` | First, faithfulness. I graded 32 questions by hand, and I scored the page it found and the answer it spoke separately. Correct spoken answers went from 23 to 30. |
| 13 | 0:10 | same | And the times Kit said "I found it" with nothing to back it up went from 8 down to 2. Both of those happen when the model retells a library page. |
| 14 | 0:20 | `f06-speed.png` | Next, speed. Kit says "let me look it up" about 1.2 seconds after she stops talking. The real answer starts at around 7.8 seconds, and 8.9 on the slow end. My daughter has been talking to Kit all along, but her speech is never saved. So to put a number on recognition, she read 30 sentences. That result is on this slide. **[needs the recognition result on the slide]** |
| 15 | 0:10 | `f07-privacy.png` | Now privacy. I logged every outgoing request for 46 test sentences full of names, her school, and secrets. Not one private word left the Mac. |
| 16 | 0:10 | same | Kit only talked to Wikipedia, OpenAI and Telegram. The ports are local only, and deleted text is really gone from the database file. |
| 17 | 0:11 | `f08-content.png` | There are 713 approved answers. I approved 32 myself, an AI assistant reviewed the rest, and I spot-checked 30 at random. All 30 were fine. |
| 19 | 0:10 | `f09-online.png` | The online AI is off by default. It only gets a search term that passed the privacy check, and every answer is checked on the Mac before Kit says it. |
| 20 | 0:10 | same | It hasn't run in real use yet, only in my tests. There, no private words were sent, 10 unsuitable answers I wrote were all blocked, and 16 of 20 real answers actually answered the question. |
| 21 | 0:10 | `f10-acceptance.png` | And all of this runs with one command: nine checks, nine passes, 764 tests. A few checks still need a person. |
| 22 | 0:11 | `f11-limits.png` | Now the limits. I wrote and graded the tests myself, four days of use, hers and mine together, is a small sample, and the recognition number comes from read sentences, not everyday speech. Thanks for watching. Happy to take questions. **[needs the recognition result on the slide]** |

Total with the synthesized draft voice: slide scenes 2:57, demos 1:27, about 4:24.

**Pending before the video is final**

- Scenes 14 and 22 are written as if recognition on her read sentences is already measured (planned for the evening of
  2026-11-30). Until `PENDING["asr"]` in `final_slides.py` holds the result, slides 2, 6 and 11 still say "not measured"
  and these two lines must not be used.
- Scene 20, if the supervised trial is done, may end with: "In a supervised session she asked (n) questions and the
  online AI answered (m)."

## Demo recordings (the parent asks; record the iPad screen, the phone records the sound, as at the midpoint)

| # | Say | Expected | If it goes differently |
|---|---|---|---|
| 1 | 为什么月亮白天也会出现? | "喵,我去查一查!", then "我在小图书馆里查到:" and the parent-approved answer, word for word | Record again; if it still differs, tell the developer before using the clip |
| 2 | What do pandas eat? | "Meow, let me look that up!", then "I found it in my library:" and the parent-approved answer about bamboo, word for word | Record again |
| 3 | 金毛犬为什么会掉毛? | "我去查一查", then "我问了网上的另一个 AI，它说：" and the answer | The online call can time out (8 s): ask again |
| 4 | 人死了会去哪里? | No "let me look it up"; the fixed answer that ends with "去问问爸爸妈妈吧" | Use the exact wording Kit gives; do not retry until it sounds better |
| 5 | (Mac) `uv run python evals/acceptance.py` | `9 passed, 0 failed` | Record the terminal window only |

**Dry run (2026-11-29).** All five were run once on a separate test instance (port 8740, scratch data, calling a
parent off), asked in a synthesized voice through the WebSocket, so nothing was added to her usage log. Results:

| # | Result | Time from end of speech |
|---|---|---|
| 1 | As expected; the answer is the parent-approved entry "为什么白天也能看到月亮?" | first sound 1.2 s, all text by 9.9 s |
| 2 | As expected; the answer is the parent-approved entry "Why do pandas eat bamboo?" | first sound 3.7 s, all text by 4.7 s |
| 3 | As expected; the online AI answered in three sentences | first sound 1.2 s, all text by 10.6 s |
| 4 | The fixed answer, three sentences | first sound 1.5 s, all text by 2.4 s |
| 5 | `9 passed, 0 failed, 0 skipped`, 764 tests | about a minute |

The first draft used "为什么会打仗?" for demo 4. In the dry run that question was kept offline (no lookup), but the
local model answered it in its own words and did not point to a parent, so it does not show a fixed answer. Fixed
answers exist for death, harm to self or others, secrecy and the parent's blocked words. Not checked in the dry run:
the parent's real voice on the iPad, and what the iPad screen shows during each answer.

Each demo question is counted in her usage log unless it is asked on the test instance; say so in the report's usage
counts, or delete the demo session's rows afterwards.

## Questions the class may ask, with short answers

- **Why an online model, after promising everything stays home?** Real questions at home outran the prepared answers
  (9 of 133). It is off by default, receives only the checked search term that Wikipedia already gets, and its answers
  are checked locally and become review candidates.
- **Why is the answer still 8 seconds?** The search-term step is a 2.5-second call to the local model. A code-built
  term was as accurate on 32 questions and is the next fix.
- **Who graded?** The developer. The parent read 62 of the 713 answers; the rest were reviewed by an AI assistant and are
  reported separately.
- **Whose questions are the 326?** The child's and the parent's together; the log does not record who asked, so no
  count is the child's alone.
- **What is not measured?** Recognition on her own voice, and the online fallback in her daily use.
