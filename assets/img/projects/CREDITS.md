# Project cover image credits

All covers are 1200×675 JPEG (q82). They were built with Pillow scripts kept outside the repo, in
`~/workspace/promo/tools/iris/` (`genart.py`, `compose.py`, `pdf_images.py`). Photos are
cover-cropped to 16:9. Figures are letterboxed on their own background colour so no data is cut off.

| id | source | license / note |
|---|---|---|
| afm-image-gen | Apple Machine Learning Research og/hero image: https://mlr.cdn-apple.com/media/hero_AFM_7f9df52a3e.png (from https://machinelearning.apple.com/research/introducing-third-generation-of-apple-foundation-models) | © Apple Inc. Marketing/editorial image, all rights reserved. Used to illustrate the author's own work at Apple. Not openly licensed. Confirm this use is acceptable before publishing. |
| homeview | Apple Newsroom og image: https://www.apple.com/newsroom/images/2026/10/meet-apple-homeview-a-new-way-to-enjoy-entertainment-and-manage-the-home/tile/Apple-HomeView-lineup-261013-lp.jpg.og.jpg | © Apple Inc. Newsroom images are provided for editorial use; not openly licensed. Padded top and bottom with the image's own background colour (not cropped). |
| player-lm | Generated (token-sequence blocks flowing into an embedding scatter) | Original, generated for this site. |
| dt-difficulty | Generated (trajectory curves into a difficulty dial) | Original, generated for this site. |
| ml-agents | https://raw.githubusercontent.com/Unity-Technologies/ml-agents/develop/com.unity.ml-agents/Documentation~/images/image-banner.png | Unity ML-Agents repo, Apache License 2.0 (© 2017 Unity Technologies). Contains Unity's logo on the character, which is a Unity trademark. |
| coop-marl | https://raw.githubusercontent.com/Unity-Technologies/ml-agents/develop/com.unity.ml-agents/Documentation~/images/dungeon_escape.png (cooperative Dungeon Escape env) | Unity ML-Agents repo, Apache License 2.0 (© 2017 Unity Technologies). |
| hf-integration | Hugging Face Deep RL Course, Unit 5 thumbnail "Introduction to Unity ML-Agents": https://huggingface.co/datasets/huggingface-deep-rl-course/course-images/resolve/main/en/unit7/thumbnail.png | The course repo (github.com/huggingface/deep-rl-class) is Apache-2.0. The image dataset declares no license of its own. Contains the Hugging Face logo/emoji and Unity env renders. Alternative (plain logo card): https://cdn-thumbnails.huggingface.co/social-thumbnails/unity.png |
| safe-voice | Generated (voice waveform passing through a shield) | Original, generated for this site. |
| kabam-rl | Generated (agent nodes on a perspective game grid) | Original, generated for this site. |
| neural-phrase | Honari-Jahromi M., Chouinard B., Blanco-Elorrieta E., Pylkkänen L., Fyshe A. (2021), *PLOS ONE* 16(1): e0242754, https://doi.org/10.1371/journal.pone.0242754. Fig 4, panel A ("Within-condition TGMs", temporal generalisation of noun decoding), from `assets/pdf/journal.pone.0242754.pdf` | CC BY 4.0. Cropped to panel A, with colour bars kept, and letterboxed on white. Attribution required (as given here). |
| msc-thesis | Same PLOS ONE article, Fig 2 ("Explanation of data, model, and testing procedures": MEG to word-embedding regression and the 2 vs. 2 test), from `assets/pdf/journal.pone.0242754.pdf` | CC BY 4.0, letterboxed on white. Attribution required (as above). |
| nli-ensemble | Figure 1 ("SVM confusion matrix on TEST", the only raster figure) from `assets/pdf/ensubmle.pdf` (Chan, Honari Jahromi, Benetti, Lakhani, Fyshe, "Ensemble Methods for Native Language Identification", BEA 2017 workshop at EMNLP), upscaled pixel-exact and placed on generated background art | The figure comes from the author's own paper. ACL Anthology papers from 2016 on are CC BY 4.0. The background and stream motif are original, generated for this site. |
| infovis-london | Fig. 1 (Tableau dashboard: London map, line length, income and house-price panels) from the report "InfoVis Final Report" by Ashley Turnbull, Maryam Honari, Olga Gould and Ying Wang (`resume_src/MaryamHonariResume/InfoVis Final Report ….pdf`) | Co-authored, unpublished course report, used with the author's own work. Mention the co-authors when crediting. Letterboxed on white. |
| fer-empathy | https://github.com/maryamhonari/empathy: `LayerVisualizations/VGGnet_aug_convolution2d_6_stitched_filters_7x7_50.png` and `Report/figure_1.png` (confusion matrix), combined on generated background art | The author's own repo (it has no LICENSE file). The background is original, generated for this site. The repo's `emojis/*.png` were deliberately **not** used: they look like Apple Color Emoji artwork (© Apple). |
| face-recognition | Generated (face-landmark mesh with a detection frame) | Original, generated for this site. |
| gpu-graphs | Generated (BFS-coloured graph over parallel lanes) | Original, generated for this site. |

## Possible upgrades (sources blocked by the proxy at build time)
- **player-lm:** a figure from the EMNLP 2024 CustomNLP4U paper (https://aclanthology.org/2024.customnlp4u-1.5.pdf, CC BY 4.0).
- **fer-empathy / face-recognition:** YouTube thumbnails of the demo videos (VA9XoLuN2gM, 7gM9-q67a1U).
- **safe-voice / coop-marl:** the og:image of https://unity.com/products/safe-voice or of the Unity ML-Agents v2.0 cooperative blog post (© Unity; marketing use).
