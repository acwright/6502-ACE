> **Archived 2026-11-28.** A review of the record, kept only here. The investigation's findings are now in 6502-ACE `Bench/ALLIANCE-RAM.md`, and the runs it read are in `Bench/logs/`.

Supply ratings for the ACE build at 5.15/5.05/4.95/4.85/4.75 V (2026-11-26). PDFs in pdf/, text in txt/, renders in img/.

5.0 V +/-5% only (4.75-5.25): U1 W65C02S (WDC 8 Apr 2022, Table 6-2 p24; AC Table 6-3 14 MHz col), U4 R6551AP (Rockwell 29651N90 Rev 4 Jun 1987, databook p2-130 Operating Conditions; AC p2-129 at +/-5% only; 1981 Rev 1 says the same), X1 ECS-100X (PDF 2024-02-06, NRND, p1).
5 V +/-10% (4.5-5.5): U8 AT28C256 (DS20006386B Table 4-1 p7), U10 MAX238 (19-4323 Rev 18 p5), U18 DS1511Y (19-6820 Rev 10/13 p2; VPF 4.20-4.50), cart SST39SF040 all grades (DS20005022F Table 5-1 p9; Table 7-1 read timing at 4.5-5.5), CF card (CF spec Rev 2.0 5/2003 sec 4.3 Table 7 p30; Rev 6.0 licensed, not read).
2.7-5.5: U7 AS6C62256 (rev 1.2 23 Mar 2016, DC table p3).
2-6 V: TI SN74HC00 SCLS181H, SN74HC02 SCLS076G, SN74HC138 SCLS107G, CD74HC30 SCHS121E (all sec 6.3 p4), SN74HC163 SCLS298D p6; Nexperia 74HC273 R8, 138 R10, 139 R6, 32 R10 (Table 5), 1G04 R7 (Table 6).
U18 pin 4 (RST, open drain) is on RESB in ACE Rev 1.0 PCB.
