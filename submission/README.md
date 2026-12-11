This folder holds the file to upload to OpenReview.

- `Trust4RSI2027_submission_anonymous.pdf` is a byte-identical copy of `../paper/main_ext2.pdf`.
- If the paper changes, rebuild `paper/main_ext2.tex` and copy the PDF here again.

- `AI4Research2027_submission_anonymous.pdf` is a byte-identical copy of `../paper/main_ai4r.pdf` (AI4Research @ AAAI-27 resubmission). If that paper changes, rebuild `paper/main_ai4r.tex` and copy the PDF here again.
- `ai4r_supplement.zip` is a byte-identical copy of `../paper/ai4r_supplement.zip`, which `paper/main_ai4r.tex` embeds in the PDF as a file attachment. Rebuild it with `outputs/robot_repair_study/make_ai4r_supplement.py` (it refuses to overwrite), then rebuild the PDF.
