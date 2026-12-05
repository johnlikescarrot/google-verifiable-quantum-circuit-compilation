Loaders angle_k_5, angle_k_6 and angle_k_7 and the reference table in asterios_v36_reference_table/ come from the output
of Asterios Panoras, https://www.kaggle.com/code/asteriospanoras/qcc-31-68159-what-we-tried-what-failed-and-why
(version 36), released under the Apache License 2.0 (notebook page, read 2026-11-20 18:20 UTC). They re-encode 56 angle
word rows of the ThemBones table so that each decodes to the same vector, with one Toffoli fewer per pass. The weights
W and offsets H2_I in mix_r46zd20Aa/dfthcsos/submission.npz are our own refit (prvsiyan). A copy of the Apache-2.0
licence text is in LICENSE in this folder.
