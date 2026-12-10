# Submission draft — HackQuest (DRAFT, checkpoint Junes sebelum final submit)

- Hackathon: 2026 Bittensor Global Hackathon (HackQuest), Track 2 Tools & Infrastructure
- Registrasi: Vexor via GitHub VexorHQ — sudah berhasil
- Deadline: 12 Jan 2027 22:59 WIB
- Repo: https://github.com/VexorHQ/subnet-stresslab
- Demo: https://vexorhq.github.io/subnet-stresslab/
- Pitch: PITCH.md di repo

## Checklist sebelum final submit

- [ ] Junes melihat repo + demo (checkpoint manusia)
- [x] Video demo v2 (demo-video-v2.mp4, narasi AI disclosed, NARRATION.md untuk rekam manusia) — upload publik pending
- [ ] Teks submission final dari PITCH.md disesuaikan ke form HackQuest
- [ ] Yes eksplisit Junes untuk final submit

## Update 8 Des 2026
- Video demo: demo-video.mp4 (42 detik, 7 slide) — upload publik masih pending checkpoint Junes
- QA dashboard live: terverifikasi, tabel 25 baris skenario x rule tampil, angka cocok ANALYSIS.md
- Tes: 23 passed

## Teks form HackQuest (siap salin)
Title: Subnet StressLab
Tagline: Stress-test your subnet's incentive mechanism against copycats, sybils, and colluding rings before you burn TAO registering it.
Description: Deterministic, dependency-free stress tester for Bittensor subnet incentive design: 5 miner strategies, 5 population scenarios, 5 reward rules, 3 deployable defenses, stake-weighted validators with consensus clip, multi-seed sweep (mean ± sd, p90 tail), interactive dashboard, and live metagraph replay of real validator weight vectors via public API. Findings: single-seed results mislead (softmax 64.6% one seed vs 38.5% ± 15.2% swept); top-k lowest mean leakage but worst tail (Gini 0.82); clipping redistributes rather than reduces leakage; defenses beat rule choice (35.8% → 25.6%); honest stake concentration barely moves leakage (35.6%) while colluding validators raise it (38.7% at 50%); real SN8 replay shows top validator at 47.1% of voter stake, Nakamoto 2. 23 tests pass. AI-assisted development and AI demo narration, disclosed.
Repo: https://github.com/VexorHQ/subnet-stresslab
Demo: https://vexorhq.github.io/subnet-stresslab/
