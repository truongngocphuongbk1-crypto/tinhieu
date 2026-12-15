# Backtest luật phá đỉnh 3 phiên (kiểu TopInvest)

Backtest luật kiểu TopInvest: PHÁ ĐỈNH 3 PHIÊN + target cố định +7% / +12%,
so với chiến lược Bắt Đáy (cùng dữ liệu 169 mã, cùng phí, cùng T+2, cùng lọc thanh khoản).

Luật suy ra từ bảng TopInvest (15/12/2026):
  - MUA khi giá đóng cửa > đỉnh cao nhất của 3 phiên trước (khớp 100% ngày mua; "Mua nếu" = đỉnh 3 phiên ở 31/31 mã).
  - T1 = giá mua × 1,07 (bán 1/2, dời cắt lỗ về giá vốn); T2 = T1 × 1,0463 (≈ +12%).
  - Điểm cân bằng / cắt lỗ = đáy thấp nhất 3 phiên gần nhất (gồm phiên mua), tối đa −7%.
Quản trị chung: bán sớm nhất T+2, phí + thuế 0,4%, đóng lệnh sau 20 phiên nếu chưa tới T1,
mỗi mã giữ 1 lệnh một lúc, thanh khoản TB 20 phiên ≥ 1 tỷ. Mua tại giá đóng cửa phiên tín hiệu.

Chạy: python ai/backtest_pha_dinh_3p.py   -> in bảng + ghi KET_QUA_PHA_DINH_3P.md


| Biến thể | Số lệnh | Thắng | TB/lệnh | Train 2017–22 → Test 2023–26 | Năm lỗ | Thị trường TỐT · TT · XẤU |
|---|---|---|---|---|---|---|
| Phá đỉnh 3 phiên (thuần, giống TopInvest) | 14732 | 54.7% | **+0.84%** | +1.16% → +0.47% | 4/10 | +0.79% · +0.87% · +0.94% |
| + giá trên EMA50 | 11459 | 54.8% | **+0.79%** | +1.10% → +0.42% | 4/10 | +0.86% · +0.82% · +0.48% |
| + khối lượng ≥ 1,2× TB20 | 11203 | 55.4% | **+0.92%** | +1.25% → +0.53% | 2/10 | +0.85% · +0.68% · +1.29% |
| + trên EMA50 + KL ≥ 1,2× | 9375 | 55.0% | **+0.84%** | +1.19% → +0.43% | 4/10 | +0.91% · +0.76% · +0.60% |
| + EMA20 > EMA50 (xu hướng tăng) | 8696 | 56.1% | **+0.99%** | +1.34% → +0.53% | 4/10 | +1.05% · +1.17% · +0.34% |
| + dưới EMA50, RSI < 45 (hồi từ đáy) | 2361 | 56.0% | **+1.11%** | +1.28% → +0.89% | 2/10 | -0.32% · +0.89% · +1.56% |
| + chỉ khi thị trường không TỐT | 7544 | 55.1% | **+0.86%** | +0.92% → +0.79% | 3/10 | – · +0.75% · +0.95% |
| Thuần, target +10% / +15% | 13746 | 49.4% | **+1.02%** | +1.40% → +0.58% | 4/10 | +0.90% · +1.06% · +1.22% |
| Thuần, target +5% / +8% | 17003 | 59.9% | **+0.59%** | +0.87% → +0.25% | 5/10 | +0.61% · +0.51% · +0.62% |

## Kết hợp với Bắt Đáy (chấm cam trong 10 phiên + phá đỉnh 3 phiên)

| Biến thể | Số lệnh | Thắng | TB/lệnh | Train → Test | Năm lỗ | TỐT · TT · XẤU |
|---|---|---|---|---|---|---|
| Chấm cam + phá đỉnh 3 phiên, target +7/+12% | 2786 | 58.8% | **+1.47%** | +1.53% → +1.38% | 2/10 | +0.16% · +1.29% · +1.87% |
| Như trên, thị trường không TỐT | 2318 | 60.7% | **+1.74%** | +1.76% → +1.72% | 0/10 | – · +1.31% · +1.87% |
| Như trên, target +10/+15% | 2236 | 56.2% | **+2.11%** | +2.15% → +2.06% | 0/10 | – · +1.34% · +2.34% |

## Mốc so sánh (KET_QUA_HOI_DONG.md)
- Bắt Đáy (luật hiện tại của bot): 2.878 lệnh, +1,90%/lệnh.
- Hạng A (Bắt Đáy khi thị trường TT/XẤU): 2.422 lệnh, +2,37%/lệnh, 0/10 năm lỗ.
- Hạng A+ (Bắt Đáy + VSA + XẤU): 298 lệnh, +5,21%/lệnh, thắng 59,1%.

**Kết luận:** luật phá đỉnh 3 phiên thuần (kiểu TopInvest) chỉ +0,84%/lệnh, giai đoạn test 2023–2026 còn +0,47%, 4/10 năm lỗ —
kém xa Bắt Đáy. Dùng phá đỉnh 3 phiên làm điểm kích hoạt cho chấm cam cũng không vượt được luật tam giác xanh + quản trị theo R hiện tại.
Không thay đổi luật bot.
