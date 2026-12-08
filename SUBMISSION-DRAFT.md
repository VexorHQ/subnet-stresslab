# Submission draft — HackQuest (DRAFT, checkpoint Junes sebelum final submit)

- Hackathon: 2026 Bittensor Global Hackathon (HackQuest), Track 2 Tools & Infrastructure
- Registrasi: Vexor via GitHub VexorHQ — sudah berhasil
- Deadline: 12 Jan 2027 22:59 WIB
- Repo: https://github.com/VexorHQ/subnet-stresslab
- Demo: https://vexorhq.github.io/subnet-stresslab/
- Pitch: PITCH.md di repo

## Checklist sebelum final submit

- [ ] Junes melihat repo + demo (checkpoint manusia)
- [x] Video demo direkam (demo-video.mp4, 42 dtk) — upload publik pending
- [ ] Teks submission final dari PITCH.md disesuaikan ke form HackQuest
- [ ] Yes eksplisit Junes untuk final submit

## Update 8 Des 2026
- Video demo: demo-video.mp4 (42 detik, 7 slide) — upload publik masih pending checkpoint Junes
- QA dashboard live: terverifikasi, tabel 25 baris skenario x rule tampil, angka cocok ANALYSIS.md
- Tes: 8 passed

## Teks form HackQuest (siap salin)
Title: Subnet StressLab
Tagline: Stress-test your subnet's incentive mechanism against copycats, sybils, and colluding rings before you burn TAO registering it.
Description: Deterministic, dependency-free simulator of Bittensor subnet incentive design: 5 miner strategies, 5 population scenarios, 5 reward rules, 3 deployable defenses, validator noise, multi-seed sweep reporting gaming leakage as mean ± sd, plus a static dashboard. Findings: single-seed results mislead (softmax 64.6% one seed vs 38.5% ± 15.2% swept); top-k lowest mean leakage but worst tail (Gini 0.82); clipping redistributes rather than reduces leakage; defenses beat rule choice (35.8% → 25.6%). AI-assisted development, disclosed.
Repo: https://github.com/VexorHQ/subnet-stresslab
Demo: https://vexorhq.github.io/subnet-stresslab/
