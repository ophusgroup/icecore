# Magnitudes for the atom-level motion model, with sources

Checked on 13 December 2026. A subagent of the motion session read every source marked "full text" as journal HTML or XML (PMC, Europe PMC, eLife). I did not read the papers myself, and the numbers below are as it reported them. Sources marked "abstract only" were not checked beyond the abstract. "Our calc" marks arithmetic done here (`differ.py`, `charging.py`).

## Damage of the macromolecules

- Grant and Grigorieff 2015, eLife 4:e06980 (full text). Critical exposure Ne(k) = 0.245 k^-1.665 + 2.81 e/Å² at 300 kV, k in 1/Å. Amplitude falls as exp(-N / 2Ne). Rotavirus VP6 at 2.6 Å, Krios, K2, 100 e/Å² in 130 frames; the first ~21 e/Å² were dropped to avoid beam-induced motion. They attribute the decay to radiation damage and note that particle motion also degrades the signal with exposure.
- Ne = 38.7 e/Å² at 20 Å and 5.27 e/Å² at 4 Å (our calc).
- Our atom-level model: each atom jumps at a rate 1/(2c) = 0.178 per e/Å², by a vector with characteristic function 1/(1 + (k/k0)^1.665), k0 = 0.231 1/Å (median jump 1.1 Å). Its mean Fourier amplitude equals the envelope exactly (`test_motion.py`). This is a calibration, not a measured mechanism.

## Water

- McMullan, Vinothkumar and Henderson 2015, Ultramicroscopy 158:26-32 (full text). Thon rings of pure amorphous ice survive in the sum of per-frame spectra but not in the spectrum of the summed movie. Fit at 1/3.7 Å: 0.37 Å² per e/Å² (per axis, by our reading); the paper gives about 1.1 Å² per e/Å² in total, so about 5 Å rms after 25 e/Å². Krios, 300 kV, Falcon II, about 300 e/Å² in 141 frames.
- Naydenova, Jia and Russo 2020, Science 370:223-226 (full text, author manuscript): water moves pseudo-diffusively at about 1 Å² per e/Å² on HexAuFoil.
- Our model: Gaussian walk, 0.37 Å² per e/Å² per axis. Over 120 e/Å² that is 11.5 Å rms in 3D (our calc).

## Collective motion: doming, tilt, drift

- Naydenova, Jia and Russo 2020 (full text): vertical ice motion of 10-50 Å per 30 e/Å² in 2 µm holes of UltrAuFoil, 150-250 Å on carbon foils (earlier work), with an abrupt correlated jump in the first ~4 e/Å². Proposed cause: vitreous ice is 6% less dense than liquid water, which leaves compressive strain; the film buckles above a hole diameter to thickness ratio of about 11, and under the beam the ice flows and the buckle grows. HexAuFoil (200-260 nm holes): particles move 0.86 Å rms in 35 e/Å². The scaling of the dome height with hole size and thickness is in the supplement, which was not read.
- Russo and Passmore 2014, Science 346:1377-1380 (full text): vertical motion with ice 76 Å on carbon against 1.9 Å on gold (16 e/Å², 300 keV); fastest in the first ~4 e/Å².
- Brilot et al. 2012, J Struct Biol 177:630-637 (full text): drum-like displacement of about 150 Å (300 kV) and up to 250 Å (200 kV, 1.6 µm holes), translation up to about 70 Å, rotation up to about 4°.
- FIB lamellae: we found no measurement of doming (Å) or tilt change (mrad) during exposure. Kong, Zottig, Elferich and Grigorieff 2026, eLife 14:RP109119 (full text): local in-plane motion in lamellae after full-frame alignment up to 20 Å, per-micrograph means from below 1 to above 6 Å (0.6 e/Å² per frame). Zheng et al. 2022, J Struct Biol X 6:100068 (AreTomo, full text): doming up to 88 Å in the image, which they read as over 100 Å out of plane, in a dataset that is not identified as a lamella. Wang et al. 2023, Sci Rep 13:5879 (text read, figures not read): extra Pt coating on 130 nm tissue lamellae reduced motion about 100x at high tilt, attributed to charging.
- Our estimate for the slide: a dome of 10-50 Å over a 1 µm radius has a maximum slope of 2-10 mrad (2H/R, our calc). For a lamella this is an assumption, not a measurement.

## Charging

- Russo and Henderson 2018a, Ultramicroscopy 187:43-49 (full text): the charged ice in each hole acts as a micro-lens; -60 ± 5 mm defocus maximised the bright spot; about 10 µrad of deflection; the potential reaches about +1 V after 10^-3 e/Å² and saturates by 10^-3 to 10^-1 e/Å². 300 kV, carbon-on-gold Quantifoil 1.2/1.3, about 500 Å ice. No areal charge density given.
- Our calc (`charging.py`): a lens of f = 60 mm is a parabolic phase with c = 2.7e-7 rad/Å², the field of a uniform disk of 9.0e-6 e/Å² net charge. It deflects by 10 µrad at r = 0.6 µm, which matches their estimate. At 3 µm underfocus it moves a feature 50 nm from the lens center by 0.025 Å.
- Russo and Henderson 2018b, Ultramicroscopy 187:56-63 (full text): microscopic charge fluctuations ("bee swarm") cut the 2.35 Å gold reflection by about 7% in amplitude at 10 µm underfocus and are negligible at 2-4 µm.

## Dose per tilt

- Tuijtel et al. 2024, Sci Adv 10:eadk6285: about 120 e/Å² over 61 tilts, 10 frames per tilt (about 2 e/Å² per tilt). AreTomo datasets: 120 e/Å² with 18 frames per tilt. The forward benchmark uses 3 e/Å² per tilt; we split it into 10 frames.

## Corrections to commonly repeated numbers

- Brilot et al. 2012 is in J Struct Biol, not Structure.
- Brilot reports about 70 Å and about 4°, not "up to 60 Å, 5°".
- Russo and Passmore 2014 measured 40x (with ice) and 60x (without), not 50x.
- McMullan's water motion is a mean-square rate (Å² per e/Å²), so the rms grows as the square root of the dose.
