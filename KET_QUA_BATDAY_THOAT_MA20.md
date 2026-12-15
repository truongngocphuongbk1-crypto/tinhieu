# Bắt Đáy + cách bán kiểu Leostock

Bắt Đáy: giữ ĐIỂM MUA (tam giác xanh), thử các cách BÁN khác nhau, gồm cách bán kiểu Leostock
(giữ tới khi giá đóng cửa < SMA20 và EMA5 < EMA10).
Điều kiện chung: 169 mã, mua tại giá đóng cửa phiên tín hiệu, bán sớm nhất T+2, phí + thuế 0,4%, thanh khoản ≥ 1 tỷ,
cắt lỗ ban đầu = max(đáy vùng, giá vào × 0,93) như bot.

Chạy: python ai/backtest_batday_thoat_ma20.py -> in bảng + ghi KET_QUA_BATDAY_THOAT_MA20.md


### Tất cả tín hiệu

| Cách bán | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB | Lãi/phiên | Train → Test | Năm lỗ | Lệnh tốt nhất 5% |
|---|---|---|---|---|---|---|---|---|---|
| Bot hiện tại (T1 2R bán 1/2, T2 4R, 20 phiên) | 2877 | 51.1% | **+1.80%** | +0.43% | 18.8 | +0.096% | +1.65% → +2.02% | 1/10 | +20.6% |
| Kiểu Leostock: giữ tới ĐỎ (chỉ cắt lỗ ban đầu) | 2899 | 43.1% | **+2.04%** | -1.05% | 17.0 | +0.120% | +2.38% → +1.58% | 2/10 | +27.1% |
| Bán 1/2 ở T1, phần còn lại giữ tới ĐỎ | 2900 | 45.0% | **+1.60%** | -0.85% | 16.9 | +0.095% | +1.67% → +1.52% | 2/10 | +20.3% |
| Như bot, nhưng khi đã XANH thì bỏ T2, giữ tới ĐỎ | 2900 | 45.0% | **+1.60%** | -0.85% | 16.9 | +0.095% | +1.67% → +1.52% | 2/10 | +20.3% |

### Hạng A (thị trường TT/XẤU)

| Cách bán | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB | Lãi/phiên | Train → Test | Năm lỗ | Lệnh tốt nhất 5% |
|---|---|---|---|---|---|---|---|---|---|
| Bot hiện tại (T1 2R bán 1/2, T2 4R, 20 phiên) | 2426 | 52.6% | **+2.14%** | +0.88% | 19.1 | +0.112% | +1.88% → +2.48% | 0/10 | +20.7% |
| Kiểu Leostock: giữ tới ĐỎ (chỉ cắt lỗ ban đầu) | 2443 | 45.4% | **+2.45%** | -0.77% | 17.4 | +0.141% | +2.76% → +2.06% | 2/10 | +28.4% |
| Bán 1/2 ở T1, phần còn lại giữ tới ĐỎ | 2444 | 46.8% | **+1.92%** | -0.59% | 17.3 | +0.111% | +1.95% → +1.89% | 0/10 | +20.8% |
| Như bot, nhưng khi đã XANH thì bỏ T2, giữ tới ĐỎ | 2444 | 46.8% | **+1.92%** | -0.59% | 17.3 | +0.111% | +1.95% → +1.89% | 0/10 | +20.8% |

### Hạng A+ (XẤU + VSA)

| Cách bán | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB | Lãi/phiên | Train → Test | Năm lỗ | Lệnh tốt nhất 5% |
|---|---|---|---|---|---|---|---|---|---|
| Bot hiện tại (T1 2R bán 1/2, T2 4R, 20 phiên) | 71 | 64.8% | **+6.54%** | +5.29% | 19.9 | +0.329% | +7.68% → +4.89% | 0/8 | +22.7% |
| Kiểu Leostock: giữ tới ĐỎ (chỉ cắt lỗ ban đầu) | 72 | 55.6% | **+4.29%** | +2.39% | 17.7 | +0.242% | +5.10% → +3.16% | 1/8 | +27.0% |
| Bán 1/2 ở T1, phần còn lại giữ tới ĐỎ | 72 | 59.7% | **+4.45%** | +4.47% | 17.0 | +0.261% | +5.11% → +3.53% | 0/8 | +18.0% |
| Như bot, nhưng khi đã XANH thì bỏ T2, giữ tới ĐỎ | 72 | 59.7% | **+4.45%** | +4.47% | 17.0 | +0.261% | +5.11% → +3.53% | 0/8 | +18.0% |

**Kết luận:** giữ tới ĐỎ (kiểu Leostock) cho lãi TB cao hơn một chút trên toàn bộ 10 năm (+2,04% so với +1,80%), nhưng nhờ vài sóng dài ở 2017–2022;
giai đoạn test 2023–2026 cách bán hiện tại của bot tốt hơn (+2,02% so với +1,58%; hạng A +2,48% so với +2,06%), tỷ lệ thắng cao hơn,
không năm nào lỗ ở hạng A. Với hạng A+, cách bán hiện tại vượt trội (+6,54% so với +4,29%). Giữ nguyên luật bán của bot.
