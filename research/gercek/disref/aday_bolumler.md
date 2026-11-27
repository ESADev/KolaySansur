# VideoSkip Exchange — dizi bölümü adayları

Kaynak: tools/gercek_vs_topla.py; katalog.json. 685 başlık, 956 video, 776 skip dosyası.
Sütunlar dosya başına (aynı sırada). sex = VideoSkip 'sex|nud' kategorisi. Seviye: 1 çocuk için sorunlu (öpüşme, konuşma, sırttan/uzak çıplaklık), 2 genç için (ima edilen seks, tutkulu öpüşme, önden çıplaklık), 3 yetişkin için (açık seks). Dosya adı bölümü doğrulamak için (yanlış bölüme yükleme olabilir).

## (a) Hafif — serbest test adayları

Ölçüt: en az bir dosyada sex aralığı var; seviye-3 toplamı ≤ 5 sn, sex toplamı ≤ 90 sn, çıplaklık etiketi ≤ 1. Bağımsız (farklı aralıklı) dosya sayısı çok olanlar, sonra küfür aralığı olanlar (ofset hizalaması) üstte. Etiket notsuz 'sex 2' gibi dosyalarda içerik türü belirsizdir.

| Dizi | Bölüm | skip id | yükleyici | sex aralık | sex sn | sv 1/2/3 | küfür | dosya adı | not |
|---|---|---|---|---|---|---|---|---|---|
| Law & Order: Special Victims Unit | S1E1 | 3348 | 1 | 1 | 1.0 | 1/0/0 | 3 | Law__Order_S1_Ep_1_Payback.skp |  |
| Game of Thrones | S4E2 | 5823 | 1 | 1 | 3.5 | 0/0/1 | 2 | gots4e2.skp |  |
| Gravity Falls | S1E3 | 366 | 1 | 2 | 6.7 | 2/0/0 | 1 | gravity-falls-episode-3_disneyplus.skp |  |
| Silo | S1E1 | 1138 | 1 | 2 | 78.0 | 2/0/0 | 10 | silos1ep1_lSeyWuT.skp |  |
| The Chair | S1E4 | 633 | 1 | 1 | 3.6 | 0/1/0 | 0 | The_Chair_2021_S._1_Ep._4_netflix.skp |  |
| Succession | S4E5 | 2593 | 1 | 1 | 3.7 | 0/0/1 | 0 | kill_list.skp |  |
| Yellowstone | S1E2 | 2820 | 1 | 1 | 3.7 | 0/0/1 | 0 | Yellowstone_T1_E2_netflix.skp |  |
| The Spy | S1E3 | 605 | 1 | 1 | 4.7 | 1/0/0 | 0 | the_spy-episode-3_netflix.skp |  |
| Gravity Falls Shorts | S1E3 | 348 | 1 | 1 | 7.0 | 0/1/0 | 0 | Gravity_Falls_Short_3_disneyplus.skp |  |
| Gravity Falls | S1E17 | 353 | 1 | 2 | 7.6 | 2/0/0 | 0 | Gravity_Falls_Episode_17_disneyplus.skp |  |
| The Lincoln Lawyer | S4E6 | 4899 | 1 | 1 | 7.9 | 0/1/0 | 0 | The_Lincoln_Lawyer_S.4_Ep.6_netflix.skp |  |
| Gravity Falls | S2E2 | 6153 | 1 | 2 | 9.3 | 2/0/0 | 0 | Gravity_Falls_Season_2_Episode_2_disneyplus-local.skp |  |
| The Night Agent | S1E6 | 714 | 1 | 1 | 10.2 | 0/1/0 | 0 | The_Night_Agent_2003_Ep._6_netflix.skp |  |
| The Night Agent | S1E3 | 711 | 1 | 1 | 10.5 | 0/1/0 | 0 | The_Night_Agent_2023_Ep._3_netflix.skp |  |
| Gravity Falls Shorts | S1E2 | 350 | 1 | 1 | 10.7 | 1/0/0 | 0 | Gravity_Falls_Short_1_disneyplus.skp |  |
| Reacher | S1E1 | 815, 684 | 2 | 2, 2 | 15.4, 15.4 | 0/2/0; 0/2/0 | 0, 0 | Reacher_2022_S._1_Ep._1_amazon_1.skp Reacher_2022_S._1_Ep._1 | aynı aralıklar: [[815, 684]] |
| Gravity Falls Shorts | S4E2 | 766 | 1 | 1 | 16.0 | 1/0/0 | 0 | Gravity_Falls_Short_15_disneyplus.skp |  |
| The Lincoln Lawyer | S2E1 | 732 | 1 | 1 | 20.0 | 0/1/0 | 0 | The_Lincoln_Lawyer_S2_Ep1_netflix.skp |  |
| Breaking Bad | S4E3 | 2160 | 1 | 2 | 24.3 | 0/2/0 | 0 | Breaking_Bad_Open_House_hdfilmcehennemi.skp |  |
| Breaking Bad | S1E3 | 1863 | 1 | 1 | 25.0 | 0/1/0 | 0 | And_the_Bags_in_the_River_hdfilmcehennemi.skp |  |
| Sanditon | S1E7 | 615 | 1 | 1 | 27.4 | 0/1/0 | 0 | Sanditon_2019_S._1_Ep._7_amazon.skp |  |
| Maid | S1E6 | 651 | 1 | 1 | 28.7 | 0/1/0 | 0 | Maid_2021_Miniseries_Ep._6_netflix.skp |  |
| The Boys | S1E5 | 5097 | 1 | 1 | 28.8 | 1/0/0 | 0 | the_boys_s01_e05_primevideo.skp |  |
| Sanditon | S1E6 | 616 | 1 | 1 | 29.5 | 0/1/0 | 0 | Sanditon_2019_S._1_Ep._6_amazon.skp |  |
| The Recruit | S2E3 | 1665 | 1 | 1 | 30.0 | 0/1/0 | 0 | The_Recruit_2022_Series_S.2_Ep3_netflix.skp |  |
| Treason | S1E1 | 308 | 1 | 1 | 30.8 | 0/1/0 | 0 | Treason_2022_Miniseries_S._1_Ep._1_netflix.skp |  |
| Sanditon | S1E8 | 614 | 1 | 1 | 31.0 | 0/1/0 | 0 | Sanditon_2019_S._1_Ep._8_amazon.skp |  |
| A Good Girl's Guide to Murder | S1E4 | 869 | 1 | 1 | 31.9 | 0/1/0 | 0 | A_Good_Girls_Guide_to_Murder_2024_Ep._4_netflix.skp |  |
| Gravity Falls | S1E16 | 351 | 1 | 3 | 33.8 | 3/0/0 | 0 | Gravity_Falls_Episode_16_disneyplus.skp |  |
| Breaking Bad | S1E2 | 1797 | 1 | 1 | 40.7 | 0/1/0 | 0 | Breaking_Bad_Cats_in_the_Bag..._hdfilmcehennemi.skp |  |
| Stranger Things | S2E6 | 512 | 1 | 1 | 42.3 | 0/1/0 | 0 | Stranger_Things_Season_2_Episode_6._The_Spy_2016.skp |  |
| The Boys | S1E2 | 4932 | 1 | 1 | 45.4 | 1/0/0 | 0 | the_boys_s01_ep2_primevideo_1.skp |  |
| A Good Girl's Guide to Murder | S1E2 | 868 | 1 | 1 | 46.0 | 0/1/0 | 0 | A_Good_Girls_Guide_to_Murder_2024_Ep._2_netflix.skp |  |
| The Boys | S1E4 | 5064 | 1 | 2 | 46.3 | 2/0/0 | 0 | the_boys_s01_e04_primevideo.skp |  |
| The Chair | S1E2 | 634 | 1 | 1 | 46.4 | 0/1/0 | 0 | The_Chair_2021_S._1_Ep._2_netflix.skp |  |
| Reacher | S3E6 | 4008 | 1 | 1 | 49.0 | 0/1/0 | 0 | Reacher_S3_Ep6_amazon.skp |  |
| ONE PIECE | S1E1 | 767 | 1 | 1 | 50.5 | 0/1/0 | 0 | One_Piece_2023_S1_Ep.1_netflix.skp |  |
| Breaking Bad | S3E3 | 2094 | 1 | 1 | 53.4 | 0/1/0 | 0 | Breaking_Bad_I.F.T._hdfilmcehennemi.skp |  |
| Matlock | S1E7 | 2754 | 1 | 1 | 53.5 | 0/1/0 | 0 | Matlock_S1_E7_paramountplus.skp |  |
| The Night Agent | S1E4 | 712 | 1 | 1 | 55.1 | 0/1/0 | 0 | The_Night_Agent_2023_Ep._4_netflix.skp |  |
| Tom Clancy's Jack Ryan | S4E1 | 731 | 1 | 1 | 56.5 | 0/1/0 | 0 | Jack_Ryan_2023_S.4_Ep.2_Triage.skp_amazon.skp |  |
| The Lincoln Lawyer | S2E2 | 733 | 1 | 1 | 61.4 | 0/1/0 | 0 | The_Lincoln_Lawyer_S2_Ep5_netflix.skp |  |
| The Lincoln Lawyer | S4E5 | 4866 | 1 | 2 | 63.9 | 0/2/0 | 0 | The_Lincoln_Lawyer_S.4_Ep.5_netflix.skp |  |
| Matlock | S1E9 | 2755 | 1 | 1 | 65.5 | 0/1/0 | 0 | Matlock_S1_E9_paramountplus.skp |  |
| The Night Agent | S1E7 | 715 | 1 | 1 | 67.3 | 0/1/0 | 0 | The_Night_Agent_2023_Ep._7_netflix.skp |  |
| The Boys | S2E4 | 5328 | 1 | 2 | 69.8 | 2/0/0 | 0 | the_boys_s02_e04_primevideo.skp |  |
| The Night Agent | S1E2 | 710 | 1 | 1 | 70.8 | 0/1/0 | 0 | The_Night_Agent_2003_Ep._2_netflix.skp |  |
| The Night Agent | S1E5 | 713 | 1 | 1 | 70.8 | 0/1/0 | 0 | The_Night_Agent_2023_Ep._5_netflix.skp |  |
| The Offer | S1E4 | 708 | 1 | 1 | 82.6 | 0/1/0 | 0 | The_Offer_2022_Ep.4_paramountplus.skp |  |
| Stranger Things | S3E2 | 654 | 1 | 1 | 85.1 | 0/1/0 | 0 | Stranger_Things_Season_3_Episode_2_2019_netflix.skp |  |
| Atlantic Crossing | S1E1 | 623 | 1 | 1 | 86.2 | 0/1/0 | 0 | Atlantic_Crossing_2021_Ep._1_of_8_amazon.skp |  |
| Tom Clancy's Jack Ryan | S4E4 | 741 | 1 | 2 | 87.0 | 0/2/0 | 0 | Jack_Ryan_2023_S.4_Ep.4_Bethesda_amazon.skp |  |
| The Boys | S1E8 | 5196 | 1 | 1 | 90.0 | 1/0/0 | 0 | the_boys_s01_e08_primevideo.skp |  |

## (b) Yoğun — kullanıcı onayı olmadan İNDİRİLMEYECEK (yalnız liste)

Ölçüt: seviye-3 ≥ 20 sn ya da çıplaklık etiketi ≥ 3 ya da sex toplamı ≥ 180 sn.

| Dizi | Bölüm | skip id | yükleyici | sex aralık | sex sn | sv 1/2/3 | küfür | dosya adı | not |
|---|---|---|---|---|---|---|---|---|---|
| Band of Brothers | S1E9 | 668 | 1 | 1 | 38.6 | 0/0/1 | 0 | Band_of_Brothers_2009_Episode_9_plex.skp |  |
| Breaking Bad | S1E1 | 1764, 1401 | 2 | 5, 1 | 228.2, 31.9 | 0/5/0; 0/1/0 | 0, 0 | Breaking_Bad_Pilot_local_-_Kopya.skp A_Good_Girls_Guide_to_M |  |
| Breaking Bad | S1E7 | 1929 | 1 | 2 | 183.0 | 0/2/0 | 0 | Breaking_Bad_A_No-Rough-Stuff-Type_Deal_hdfilmcehennemi.skp |  |
| Breaking Bad | S3E11 | 2127 | 1 | 2 | 297.2 | 0/2/0 | 0 | Breaking_Bad_Abiquiu_hdfilmcehennemi.skp |  |
| Breaking Bad | S3E12 | 2128 | 1 | 2 | 301.0 | 0/2/0 | 0 | Breaking_Bad_Half_Measures_hdfilmcehennemi.skp |  |
| Breaking Bad | S3E4 | 4702, 2095 | 2 | 1, 2 | 24.7, 282.2 | 0/1/0; 0/2/0 | 0, 0 | Breaking_Bad_Green_Light_hdfilmcehennemi_pJsvRDp.skp Breakin |  |
| Breaking Bad | S4E5 | 2193 | 1 | 1 | 236.4 | 0/1/0 | 0 | Breaking_Bad_Shotgun_hdfilmcehennemi.skp |  |
| Chernobyl | S1E3 | 591, 485 | 2 | 1, 8 | 121.9, 45.8 | 0/0/1; 6/2/0 | 0, 0 | Chernobyl_2019._Episode_3_amazon.skp Chernobyl_2019._Episode |  |
| Creature Commandos | S1E1 | 4107 | 1 | 12 | 134.9 | 9/3/0 | 1 | creature.commandos-S1E1_hbomax_V3_.skp |  |
| Death by Lightning | S1E3 | 4305 | 1 | 1 | 48.6 | 0/0/1 | 0 | Death_by_Lightning_2025_Ep.3_Casus_Belli_netflix.skp |  |
| FUBAR | S1E3 | 721 | 1 | 3 | 344.0 | 0/3/0 | 0 | Fubar_2023_S.1_Ep.3_netflix.skp |  |
| Game of Thrones | S1E1 | 5889, 5791, 769, 384 | 4 | 6, 14, 3, 6 | 522.3, 404.0, 385.0, 522.3 | 0/0/6; 0/0/14; 0/0/3; 0/0/6 | 0, 4, 0, 0 | gots1e1_hbomax.skp gots1e1.skp gots1e2_hbomax.skp gots1e1_hb | aynı aralıklar: [[5889, 384]] |
| Game of Thrones | S1E10 | 5801, 386 | 2 | 5, 4 | 212.0, 516.0 | 0/0/5; 0/0/4 | 0, 0 | gots1e10.skp gots1e10_hbomax.skp |  |
| Game of Thrones | S1E2 | 5792, 387 | 2 | 3, 3 | 271.0, 385.0 | 0/1/2; 0/0/3 | 0, 0 | gots1e2.skp gots1e2_hbomax.skp |  |
| Game of Thrones | S1E3 | 5793, 388 | 2 | 4, 4 | 62.0, 125.0 | 0/0/4; 0/0/4 | 2, 0 | gots1e3.skp gots1e3_hbomax.skp |  |
| Game of Thrones | S1E4 | 5794, 389 | 2 | 2, 1 | 294.0, 297.0 | 0/0/2; 0/0/1 | 0, 0 | gots1e4.skp gots1e4_hbomax.skp |  |
| Game of Thrones | S1E5 | 5795, 390 | 2 | 11, 3 | 275.3, 263.0 | 0/0/11; 0/0/3 | 3, 0 | gots1e5.skp gots1e5_hbomax.skp |  |
| Game of Thrones | S1E6 | 5796, 391 | 2 | 8, 3 | 107.0, 290.0 | 0/0/8; 0/0/3 | 3, 0 | gots1e6.skp gots1e6_hbomax.skp |  |
| Game of Thrones | S1E7 | 5797, 392 | 2 | 6, 2 | 292.2, 333.0 | 0/0/6; 0/0/2 | 1, 0 | gots1e7.skp gots1e7_hbomax.skp |  |
| Game of Thrones | S1E9 | 5800, 385 | 2 | 2, 2 | 46.0, 199.0 | 0/0/2; 0/0/2 | 1, 0 | gots1e9.skp gots1e9_hbomax.skp |  |
| Game of Thrones | S2E1 | 5802 | 1 | 3 | 114.1 | 0/0/3 | 3 | gots2e1.skp |  |
| Game of Thrones | S2E10 | 5811 | 1 | 4 | 31.5 | 0/0/4 | 7 | gots2e10.skp |  |
| Game of Thrones | S2E2 | 5803 | 1 | 5 | 332.0 | 0/0/5 | 4 | gots2e2.skp |  |
| Game of Thrones | S2E3 | 5804 | 1 | 5 | 251.0 | 0/0/5 | 1 | gots2e3.skp |  |
| Game of Thrones | S2E4 | 5805 | 1 | 10 | 281.8 | 0/0/10 | 1 | gots2e4.skp |  |
| Game of Thrones | S2E6 | 5807 | 1 | 3 | 96.0 | 0/0/3 | 3 | gots2e6.skp |  |
| Game of Thrones | S2E7 | 5808 | 1 | 4 | 21.2 | 0/0/4 | 3 | gots2e7.skp |  |
| Game of Thrones | S2E8 | 5809 | 1 | 1 | 61.0 | 0/0/1 | 2 | gots2e8.skp |  |
| Game of Thrones | S2E9 | 5810 | 1 | 13 | 131.2 | 0/0/13 | 10 | gots2e9.skp |  |
| Game of Thrones | S3E1 | 5812 | 1 | 1 | 64.0 | 0/0/1 | 0 | gots3e1.skp |  |
| Game of Thrones | S3E10 | 5821 | 1 | 1 | 67.5 | 0/0/1 | 2 | gots3e10.skp |  |
| Game of Thrones | S3E3 | 5814 | 1 | 5 | 164.5 | 0/0/5 | 3 | gots3e3.skp |  |
| Game of Thrones | S3E5 | 5816 | 1 | 10 | 255.9 | 0/0/10 | 1 | gots3e5.skp |  |
| Game of Thrones | S3E7 | 5818 | 1 | 14 | 402.1 | 0/0/14 | 7 | gots3e7.skp |  |
| Game of Thrones | S3E8 | 5819 | 1 | 17 | 428.8 | 0/0/17 | 7 | gots3e8.skp |  |
| Game of Thrones | S4E1 | 5822 | 1 | 6 | 122.6 | 0/0/6 | 6 | gots4e1.skp |  |
| Game of Thrones | S4E3 | 5824 | 1 | 5 | 204.0 | 0/0/5 | 4 | gots4e3.skp |  |
| Game of Thrones | S4E4 | 5825 | 1 | 1 | 145.5 | 0/0/1 | 6 | gots4e4.skp |  |
| Game of Thrones | S4E6 | 5827 | 1 | 7 | 173.4 | 0/0/7 | 3 | gots4e6.skp |  |
| Game of Thrones | S4E7 | 5828 | 1 | 8 | 162.9 | 0/0/8 | 6 | gots4e7.skp |  |
| Game of Thrones | S4E8 | 5829 | 1 | 2 | 101.0 | 0/0/2 | 3 | gots4e8.skp |  |
| Game of Thrones | S5E1 | 5832 | 1 | 4 | 377.9 | 0/0/4 | 4 | gots5e1.skp |  |
| Game of Thrones | S5E10 | 5841 | 1 | 27 | 224.7 | 0/0/27 | 8 | gots5e10.skp |  |
| Game of Thrones | S5E3 | 5834 | 1 | 14 | 236.2 | 0/0/14 | 1 | gots5e3.skp |  |
| Game of Thrones | S5E4 | 5835 | 1 | 6 | 96.2 | 0/0/6 | 6 | gots5e4.skp |  |
| Game of Thrones | S5E5 | 5836 | 1 | 7 | 119.4 | 0/0/7 | 0 | gots5e5.skp |  |
| Game of Thrones | S5E6 | 5837 | 1 | 1 | 21.1 | 0/0/1 | 2 | gots5e6.skp |  |
| Game of Thrones | S5E7 | 5838 | 1 | 10 | 204.9 | 0/0/10 | 3 | gots5e7.skp |  |
| Game of Thrones | S5E9 | 5840 | 1 | 4 | 17.5 | 0/0/4 | 1 | gots5e9.skp |  |
| Game of Thrones | S6E1 | 5842 | 1 | 2 | 86.7 | 0/0/2 | 7 | gots6e1.skp |  |
| Game of Thrones | S6E2 | 5843 | 1 | 5 | 39.4 | 0/0/5 | 3 | gots6e2.skp |  |
| Game of Thrones | S6E3 | 5844 | 1 | 4 | 41.7 | 0/0/4 | 6 | gots6e3.skp |  |
| Game of Thrones | S6E4 | 5845 | 1 | 11 | 83.6 | 0/0/11 | 0 | gots6e4.skp |  |
| Game of Thrones | S6E5 | 5846 | 1 | 1 | 46.2 | 0/0/1 | 1 | gots6e5.skp |  |
| Game of Thrones | S6E7 | 5848 | 1 | 5 | 200.0 | 0/0/5 | 12 | gots6e7.skp |  |
| Game of Thrones | S6E8 | 5849 | 1 | 3 | 47.9 | 0/0/3 | 15 | gots6e8.skp |  |
| Game of Thrones | S7E1 | 5852 | 1 | 6 | 96.3 | 0/0/6 | 3 | gots7e1.skp |  |
| Game of Thrones | S7E2 | 5853 | 1 | 1 | 157.0 | 0/0/1 | 0 | gots7e2.skp |  |
| Game of Thrones | S7E3 | 5854 | 1 | 2 | 27.5 | 0/0/2 | 0 | gots7e3.skp |  |
| Game of Thrones | S7E7 | 5858 | 1 | 2 | 27.3 | 0/0/2 | 8 | gots7e7.skp |  |
| Game of Thrones | S8E1 | 5859 | 1 | 1 | 71.5 | 0/0/1 | 2 | gots8e1.skp |  |
| Game of Thrones | S8E2 | 5860 | 1 | 1 | 45.0 | 0/0/1 | 5 | gots8e2.skp |  |
| Game of Thrones | S8E4 | 5862 | 1 | 2 | 28.8 | 0/0/2 | 13 | gots8e4.skp |  |
| Gravity Falls | S1E19 | 352 | 1 | 3 | 13.7 | 3/0/0 | 0 | Gravity_Falls_Episode_19_disneyplus.skp |  |
| Gravity Falls | S1E2 | 357 | 1 | 7 | 20.1 | 7/0/0 | 0 | Gravity_Falls_Episode_2_disneyplus.skp |  |
| Gravity Falls | S1E5 | 356 | 1 | 3 | 7.3 | 3/0/0 | 0 | gravity-falls-episode-5_disneyplus.skp |  |
| Gravity Falls Shorts | S1E1 | 349 | 1 | 5 | 17.1 | 5/0/0 | 0 | Gravity_Falls_Short_2_disneyplus.skp |  |
| Hanna | S3E2 | 819 | 1 | 1 | 37.7 | 0/0/1 | 0 | Hanna_2019_S.3_E.2_amazon.skp |  |
| House of the Dragon | S1E1 | 381 | 1 | 3 | 353.1 | 0/1/2 | 0 | House_of_the_Dragon_2022_-_S01E01_plex.skp |  |
| House of the Dragon | S2E3 | 831 | 1 | 3 | 353.1 | 0/1/2 | 0 | House_of_the_Dragon_2022_-_S01E01_plex_1.skp |  |
| Mare of Easttown | S1E2 | 613 | 1 | 4 | 17.8 | 0/4/0 | 0 | Mare_of_Easttown_2021_S.1_Ep.2_Fathers_amazon.skp |  |
| Masters of the Air | S1E4 | 798 | 1 | 1 | 196.8 | 0/0/1 | 0 | Masters_of_the_Air_S1_Ep4_apple.skp |  |
| Peacemaker | S1E2 | 6186 | 1 | 2 | 31.9 | 0/0/2 | 0 | peacemaker_S1_EP2_hbomax.skp |  |
| Peacemaker | S2E1 | 3910 | 1 | 2 | 73.7 | 0/0/2 | 0 | Peacemaker_S02E01_hbomax.skp |  |
| Peaky Blinders | S1E1 | 2325, 2292 | 1 | 1, 1 | 47.3, 45.4 | 0/0/1; 0/0/1 | 0, 0 | episode1_netflix_2.skp episode1_netflix.skp |  |
| Peaky Blinders | S1E2 | 2787 | 1 | 2 | 28.9 | 0/0/2 | 0 | peaky_1_1_netflix.skp |  |
| Peaky Blinders | S1E3 | 2788 | 1 | 4 | 64.6 | 0/0/4 | 0 | blinders_3_netflix_2.skp |  |
| Reacher | S1E2 | 683 | 1 | 4 | 296.3 | 0/1/3 | 0 | Reacher_2022_S._1_Ep._2_amazon.skp |  |
| Reacher | S1E4 | 682 | 1 | 1 | 104.9 | 0/0/1 | 0 | Reacher_2022_S._1_Ep._4_amazon.skp |  |
| Reacher | S1E5 | 681 | 1 | 2 | 163.5 | 0/1/1 | 0 | Reacher_2022_S._1_Ep._5_amazon.skp |  |
| Reacher | S2E2 | 794 | 1 | 1 | 141.3 | 0/0/1 | 0 | Reacher_2023_S.2_Ep.2_amazon.skp |  |
| Reacher | S2E6 | 795 | 1 | 1 | 77.5 | 0/0/1 | 0 | Reacher_2024_S.2_Ep.6_amazon.skp |  |
| Sanditon | S1E1 | 618 | 1 | 2 | 69.9 | 0/1/1 | 0 | Sanditon_2019_S._1_Ep._1_amazon.skp |  |
| Slow Horses | S3E1 | 786 | 1 | 2 | 260.8 | 0/0/2 | 0 | Slow_Horses_S3_E1_apple.skp |  |
| Stranger Things | S1E2 | 513 | 1 | 3 | 164.0 | 0/1/2 | 0 | Stranger_Things_Season_1_Episode_2_The_Weirdo_on_Maple_Stree |  |
| Stranger Things | S3E1 | 655 | 1 | 3 | 243.4 | 0/3/0 | 0 | Stranger_Things_2019_S._3_Ep._1_netflix.skp |  |
| Stranger Things | S4E9 | 691 | 1 | 1 | 247.6 | 0/1/0 | 0 | Stranger_Things_2022_S.4_Ep.9_The_Piggyback_netflix.skp |  |
| Succession | S1E3 | 2425 | 1 | 3 | 101.4 | 0/0/3 | 0 | lifeboats_lp3btkg.skp |  |
| Succession | S1E4 | 2523 | 1 | 2 | 21.9 | 0/0/2 | 0 | sad_sack_wasp_trap_WMFGZdZ.skp |  |
| Succession | S1E7 | 2457 | 1 | 1 | 25.7 | 0/0/1 | 0 | austerlitz.skp |  |
| Succession | S2E3 | 2559 | 1 | 1 | 25.7 | 0/0/1 | 0 | hunting.skp |  |
| Succession | S2E4 | 2589 | 1 | 2 | 39.0 | 0/0/2 | 0 | safe_room.skp |  |
| Succession | S2E5 | 2590 | 1 | 6 | 184.6 | 0/0/6 | 0 | tern_haven.skp |  |
| Succession | S3E8 | 2592 | 1 | 5 | 24.9 | 0/0/5 | 0 | chiantishire.skp |  |
| The Billion Dollar Code | S1E2 | 675 | 1 | 3 | 116.0 | 0/0/3 | 0 | The_Billion_Dolar_Code_2021_Ep_2.skp |  |
| The Boys | S1E3 | 5032 | 1 | 6 | 125.3 | 6/0/0 | 0 | the_boys_s01_e03_primevideo_tVAQCOF.skp |  |
| The Boys | S2E6 | 5691 | 1 | 11 | 121.7 | 7/0/4 | 0 | the_boys_s02_e06_primevideo.skp |  |
| The Boys | S2E7 | 5692 | 1 | 11 | 323.5 | 4/4/3 | 0 | the_boys_s2_e7_primevideo.skp |  |
| The Boys | S2E8 | 5724 | 1 | 3 | 69.5 | 1/1/1 | 0 | the_boys_s2_e8_primevideo.skp |  |
| The Chair | S1E1 | 635 | 1 | 1 | 24.0 | 0/0/1 | 0 | The_Chair_2021_S._1_Ep._1_netflix.skp |  |
| The Crown | S1E1 | 640 | 1 | 1 | 32.5 | 0/0/1 | 0 | The_Crown_2016_S._1_Ep._1_netflix.skp |  |
| The Crown | S2E7 | 639 | 1 | 8 | 764.1 | 0/7/1 | 0 | The_Crown_2017_S._2_Ep._7_netflix.skp |  |
| The Crown | S6E9 | 782 | 1 | 1 | 242.4 | 0/1/0 | 0 | The_Crown_2023_S.6_Ep._9_Hope_Street_netflix.skp |  |
| The Day Today | S1E3 | 762 | 1 | 3 | 53.8 | 2/1/0 | 10 | the_day_today_episode_3_local_2.skp |  |
| The Lincoln Lawyer | S1E1 | 699 | 1 | 3 | 15.3 | 0/3/0 | 0 | The_Lincoln_Lawyer_2022_S.1_E.p.1_netflix.skp |  |
| The Lincoln Lawyer | S4E2 | 4833 | 1 | 1 | 146.1 | 0/0/1 | 0 | The_Lincoln_Lawyer_S.4_Ep.2_netflix.skp |  |
| The Offer | S1E2 | 707 | 1 | 3 | 461.7 | 0/3/0 | 0 | The_Offer_2022_Ep._2_paramountplus.skp |  |
| The Offer | S1E7 | 709 | 1 | 2 | 354.5 | 0/2/0 | 0 | The_Offer_2022_Ep.7_paramountplus.skp |  |
| The Recruit | S1E4 | 1534 | 1 | 2 | 247.1 | 0/2/0 | 0 | The_Recruit_2022_Series_S.1_Ep.4_netflix.skp |  |
| The Recruit | S1E7 | 1599 | 1 | 1 | 269.1 | 0/0/1 | 0 | The_Recruit_2022_Series_S.1_Ep7_netflix.skp |  |
| The Spy | S1E1 | 607 | 1 | 2 | 53.2 | 0/0/2 | 0 | the_spy-episode-1_netflix.skp |  |
| The Spy | S1E2 | 606 | 1 | 2 | 43.4 | 0/0/2 | 0 | the_spy-episode-2_netflix.skp |  |
| The Spy | S1E4 | 604 | 1 | 3 | 56.0 | 0/0/3 | 0 | the_spy-episode-4_netflix.skp |  |
| The Spy | S1E5 | 603 | 1 | 5 | 81.8 | 0/2/3 | 0 | the_spy-episode-5_netflix.skp |  |
| The Terminal List | S1E3 | 690 | 1 | 2 | 203.1 | 0/2/0 | 0 | The_Terminal_List_2022_S.1_Ep.3_amazon.skp |  |
| Tom Clancy's Jack Ryan | S1E2 | 569 | 1 | 1 | 231.1 | 0/0/1 | 0 | Jack_Ryan_2018_Episode_1.2_French_Connection.skp |  |
| Tom Clancy's Jack Ryan | S1E3 | 568 | 1 | 1 | 279.7 | 0/0/1 | 0 | Jack_Ryan_2018_Episode_1.3_Black_22.skp |  |
| Tom Clancy's Jack Ryan | S1E4 | 567 | 1 | 2 | 235.9 | 0/0/2 | 0 | Jack_Ryan_2018_Episode_1.4_The_Wolf.skp |  |
| Tom Clancy's Jack Ryan | S1E6 | 566 | 1 | 2 | 31.7 | 0/0/2 | 0 | Jack_Ryan_2018_Episode_1.6_Sources_and_Methods.skp |  |
| Yellowstone | S1E1 | 822 | 1 | 2 | 189.7 | 0/2/0 | 0 | yellowstone_s01e01_netflix.skp |  |
| Yellowstone | S1E3 | 2853 | 1 | 4 | 414.7 | 0/0/4 | 0 | Yellowstone_T1_E3_netflix.skp |  |
| Yellowstone | S1E5 | 2854 | 1 | 2 | 101.4 | 0/0/2 | 0 | Yellowstone_T1_E5_netflix.skp |  |
| Yellowstone | S1E8 | 2855 | 1 | 3 | 183.3 | 0/0/3 | 0 | Yellowstone_T1_E8_netflix.skp |  |
| Yellowstone | S1E9 | 2856 | 1 | 3 | 406.4 | 0/0/3 | 0 | Yellowstone_T1_E9_netflix.skp |  |
