# QCC DQI swap collapse (f56b04c71389)

`dqi_f56b04c71389.kmb` is the 890-qubit DQI decoder published as version 2 of the notebook
"QCC | Swap Collapse + Leaf Port DQI" (formerly "QCC | Semantic Swap-Collapse DQI | LB 28.2384").

It is the public decoder `4471b4933c18` with one change, made twice: in the forward pass the two conditional swaps
CSWAP(q864; S68, B), CSWAP(q864; S69, B) (operations 21,597,368-21,597,439 of 4471b493) are replaced by one
CSWAP(q864; S68, S69), and the reverse pass is changed in the mirror way (operations 45,343,176-45,343,247, flag q872).
24 fewer Toffolis per shot, 890 qubits. SHA-256 f56b04c7138951cdbb2133dd6ea0dfb896528a1adc930597f02593a0506197a8.

Lineage (Apache-2.0, see NOTICE_SYED_ASAD_ALI): Syed Asad Ali's DQI decoder line (original builder), with later work by
Hayato Hikawa, boristown, Balram Srinivasan, Grant Prater, Atakan Aldemir, James Barlow (manwithacat), VUMANIAcom,
Ertugrul Ozer and Koushik Rudra (4471b4933c18). The swap collapse is by goodpjw2008. This file is released under
Apache-2.0 like the decoder it derives from.
