# Backtest Hội đồng AI – 9 trường phái + Thị trường chung

Cập nhật 2026-12-11 00:31 · 169 mã · dữ liệu 2016-12-08 → 2026-12-10 · phí + thuế 0,4%/lệnh · T+2 · chỉ mã thanh khoản ≥ 1 tỷ/phiên · tối ưu trên 2017–2022, **kiểm tra trên 2023–2026** (dữ liệu không dùng để tối ưu).

Khung quản lý lệnh chung (giống bot): cắt lỗ = cao hơn giữa mức của trường phái và giá mua − 7%; T1 = 2R (≥ 5%) bán 1/2 rồi về vốn; T2 = 4R (≥ 10%); quá 20 phiên chưa tới T1 thì bán.

**Lưu ý:** mỗi trường phái được viết thành luật máy theo tài liệu người dùng giao. Đây là bản xấp xỉ; khi Claude đọc chart bằng mắt có thể tinh tế hơn. Kết quả quá khứ không đảm bảo tương lai.

## 1. Phương án đề xuất

| Phương án | Lệnh | Thắng | Lãi TB/lệnh | Giữ TB | Lãi/phiên | Năm lỗ | Tối ưu → Kiểm tra (lãi/lệnh) |
|---|---:|---:|---:|---:|---:|---:|---|
| Bắt Đáy như bot hiện nay | 2.876 | 49,7% | 1,98% | 19,1 | 0,104% | 1/10 | 2,03% → 1,91% |
| A+ Bắt Đáy + VSA xác nhận, thị trường XẤU | 298 | 59,1% | 5,21% | 20,9 | 0,249% | 1/9 | 4,96% → 5,57% |
| Bắt Đáy + VSA xác nhận, thị trường TRUNG TÍNH | 51 | 33,3% | -0,61% | 18,3 | -0,034% | 6/9 | 0,71% → -1,47% |
| Bắt Đáy + VSA xác nhận, thị trường TỐT | 37 | 43,2% | 1,05% | 14,6 | 0,072% | 5/10 | 0,37% → 2,18% |
| A Bắt Đáy khi thị trường TRUNG TÍNH/XẤU | 2.422 | 51,1% | 2,37% | 19,5 | 0,122% | 0/10 | 2,34% → 2,41% |
| Bắt Đáy khi thị trường TỐT | 467 | 42,2% | -0,09% | 17,1 | -0,005% | 5/10 | 0,65% → -1,54% |
| B VSA mọi thời tiết | 4.240 | 50,2% | 1,75% | 19,3 | 0,090% | 2/10 | 2,40% → 1,02% |
| B VSA khi thị trường TỐT | 2.925 | 50,9% | 1,88% | 19,5 | 0,096% | 4/10 | 2,40% → 1,26% |
| Danh mục A + B (Bắt Đáy TT/XẤU + VSA) | 6.049 | 50,5% | 1,94% | 19,3 | 0,100% | 3/10 | 2,22% → 1,61% |
| Bắt Đáy xác nhận bởi ≥ 1 phái bất kỳ | 1.158 | 51,2% | 2,36% | 19,4 | 0,122% | 4/10 | 2,48% → 2,23% |
| Bắt Đáy + xác nhận Wyckoff | 548 | 48,9% | 1,27% | 18,4 | 0,069% | 4/10 | 1,70% → 0,98% |
| Bắt Đáy + xác nhận Price Action | 43 | 53,5% | 1,42% | 20,3 | 0,070% | 5/10 | 1,68% → 1,02% |
| Bắt Đáy + xác nhận SMC | 27 | 44,4% | 2,30% | 16,1 | 0,142% | 2/7 | 3,55% → 0,74% |
| Bắt Đáy + xác nhận Ichimoku | 158 | 51,3% | 1,73% | 19,0 | 0,091% | 5/10 | 2,22% → 0,73% |
| Bắt Đáy + xác nhận Sóng Elliott | 45 | 48,9% | 1,15% | 19,0 | 0,061% | 4/10 | -0,13% → 3,99% |
| Bắt Đáy + xác nhận Fibonacci | 300 | 55,7% | 2,14% | 20,6 | 0,104% | 4/10 | 1,71% → 2,78% |
| Bắt Đáy + xác nhận Chỉ báo kỹ thuật | 16 | 37,5% | -0,59% | 21,6 | -0,027% | 4/6 | -0,78% → -0,29% |

## 2. Từng trường phái (đứng một mình)

| Trường phái | Lệnh | Thắng | Lãi TB/lệnh | Giữ TB | Lãi/phiên | Năm lỗ | Tối ưu → Kiểm tra |
|---|---:|---:|---:|---:|---:|---:|---|
| Wyckoff | 524 | 42,9% | -0,22% | 13,5 | -0,016% | 4/10 | 0,12% → -0,57% |
| VSA – Khối lượng | 4.560 | 52,2% | 1,39% | 15,3 | 0,091% | 3/10 | 1,95% → 0,77% |
| Price Action | 4.328 | 43,7% | 0,37% | 12,3 | 0,030% | 4/10 | 0,75% → -0,06% |
| SMC | 4.413 | 41,7% | 0,14% | 12,2 | 0,012% | 5/10 | 0,46% → -0,23% |
| Ichimoku | 3.774 | 41,9% | 1,00% | 12,3 | 0,082% | 4/10 | 1,68% → 0,37% |
| Sóng Elliott | 1.933 | 46,7% | 0,69% | 16,9 | 0,041% | 4/10 | 1,13% → 0,19% |
| Fibonacci | 2.114 | 44,3% | 0,46% | 18,3 | 0,025% | 5/10 | 1,41% → -0,61% |
| Chỉ báo kỹ thuật | 1.582 | 37,7% | 0,86% | 11,4 | 0,075% | 3/10 | 1,63% → 0,22% |
| Bắt Đáy (của bạn) | 2.878 | 49,7% | 1,90% | 18,3 | 0,104% | 2/10 | 1,95% → 1,84% |

## 3. Thị trường chung tác động thế nào (lãi TB mỗi lệnh theo thời tiết lúc mua)

Số phiên: TỐT 1269, TRUNG TÍNH 499, XẤU 646. Thời tiết = VNINDEX so với EMA50 + EMA20 so với EMA50 + độ rộng (% mã trên EMA50).

| Trường phái | TỐT | TRUNG TÍNH | XẤU |
|---|---:|---:|---:|
| Wyckoff | -1,05% (133) | 0,26% (165) | -0,08% (226) |
| VSA – Khối lượng | 1,55% (2910) | 1,00% (923) | 1,22% (727) |
| Price Action | 0,47% (2976) | 0,38% (818) | -0,18% (534) |
| SMC | 0,39% (2595) | -0,11% (1022) | -0,35% (796) |
| Ichimoku | 1,18% (2365) | 0,91% (839) | 0,42% (570) |
| Sóng Elliott | 0,54% (1210) | 1,59% (395) | 0,13% (328) |
| Fibonacci | 0,67% (1027) | 1,30% (595) | -0,99% (492) |
| Chỉ báo kỹ thuật | 0,86% (773) | 0,91% (451) | 0,78% (358) |
| Bắt Đáy (của bạn) | -0,21% (457) | 2,14% (597) | 2,35% (1824) |

## 4. Hội đồng bỏ phiếu theo trọng số (cách cũ)

| Bộ trọng số | Ngưỡng | Lệnh | Lãi tối ưu | Lãi kiểm tra |
|---|---:|---:|---:|---:|
| Đều nhau (1) | 0,4 | 4282 | 1,37% | 0,27% |
| Trọng số cũ (phán đoán) | 0,4 | 4216 | 1,33% | 0,37% |
| Theo hiệu quả từng trường phái | 0,4 | 3974 | 1,71% | 0,50% |
| Tốt nhất sau khi thử 15 cấu hình hàng đầu / 253 bộ | 0,8 | 1081 | 2,39% | 0,71% |

→ Bỏ phiếu đơn thuần **kém hơn** dùng Bắt Đáy làm tín hiệu chính và các phái khác làm xác nhận.

## 5. Trọng số biểu quyết mới (khi Claude đọc chart)

Tỷ lệ với lãi mỗi phiên giữ hàng 10 năm, quy Bắt Đáy = 2; tối thiểu 0,2 (chỉ làm bối cảnh).

| Trường phái | Cũ (phán đoán) | Mới (backtest) |
|---|---:|---:|
| Wyckoff | 1,3 | 0,2 |
| VSA – Khối lượng | 1,1 | 1,7 |
| Price Action | 1,2 | 0,6 |
| SMC | 1,0 | 0,2 |
| Ichimoku | 0,9 | 1,6 |
| Sóng Elliott | 0,7 | 0,8 |
| Fibonacci | 0,7 | 0,5 |
| Chỉ báo kỹ thuật | 0,9 | 1,4 |
| Bắt Đáy (của bạn) | 1,0 | 2,0 |

## 6. Theo năm – hai hạng tốt nhất

**A+ Bắt Đáy + VSA xác nhận, thị trường XẤU**

| Năm | Lệnh | Thắng | Lãi TB |
|---|---:|---:|---:|
| 2018 | 25 | 36,0% | -3,19% |
| 2019 | 6 | 50,0% | 1,20% |
| 2020 | 50 | 50,0% | 2,93% |
| 2021 | 1 | 100,0% | 6,57% |
| 2022 | 95 | 53,7% | 8,39% |
| 2023 | 8 | 87,5% | 5,90% |
| 2024 | 10 | 40,0% | 0,27% |
| 2025 | 68 | 77,9% | 7,21% |
| 2026 | 35 | 65,7% | 3,81% |

**A Bắt Đáy khi thị trường TRUNG TÍNH/XẤU**

| Năm | Lệnh | Thắng | Lãi TB |
|---|---:|---:|---:|
| 2017 | 6 | 66,7% | 3,51% |
| 2018 | 207 | 44,4% | 0,11% |
| 2019 | 167 | 43,7% | 0,13% |
| 2020 | 221 | 59,7% | 6,18% |
| 2021 | 86 | 73,3% | 8,98% |
| 2022 | 666 | 39,0% | 1,44% |
| 2023 | 138 | 58,0% | 3,08% |
| 2024 | 248 | 56,0% | 1,86% |
| 2025 | 297 | 70,7% | 4,94% |
| 2026 | 386 | 47,7% | 0,57% |

*Chạy lại: `python ai/backtest_hoi_dong.py` (khoảng 76 giây; tín hiệu được lưu cache, sửa luật 1 trường phái chỉ tính lại trường phái đó).*
