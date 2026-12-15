# Backtest luật Leostock (giá cắt SMA20)

Backtest luật kiểu Leostock "XANH vào – ĐỎ ra" (suy ra từ ảnh chụp ngày 15/12/2026):
  - XANH (mua): giá đóng cửa vượt lên trên SMA20 (đường giữa Bollinger 20,2).
  - ĐỎ (bán):  giá đóng cửa thủng xuống dưới SMA20 VÀ EMA5 < EMA10.
  - Mục tiêu hiển thị: giá chuyển xanh × 1,2 / 1,4 / 1,8.
So với Bắt Đáy và luật phá đỉnh 3 phiên (TopInvest). Cùng điều kiện: 169 mã, mua tại giá đóng cửa phiên tín hiệu,
bán sớm nhất T+2, phí + thuế 0,4%/lệnh, thanh khoản TB 20 phiên ≥ 1 tỷ, mỗi mã 1 lệnh một lúc.

Chạy: python ai/backtest_leostock_ma20.py  -> in bảng + ghi KET_QUA_LEOSTOCK_MA20.md


| Biến thể | Số lệnh | Thắng | TB/lệnh | Trung vị | Giữ TB (phiên) | Lãi/phiên giữ | Train 2017–22 → Test 2023–26 | Năm lỗ | TỐT · TT · XẤU |
|---|---|---|---|---|---|---|---|---|---|
| Leostock thuần (XANH > SMA20, ĐỎ < SMA20 & EMA5<EMA10) | 13485 | 30.3% | **+1.49%** | -1.81% | 12.6 | +0.119% | +2.46% → +0.56% | 2/10 | +1.52% · +1.61% · +1.33% |
| Bán ngay khi thủng SMA20 (bỏ lọc EMA5/EMA10) | 15682 | 28.3% | **+1.26%** | -1.59% | 10.4 | +0.122% | +2.12% → +0.44% | 2/10 | +1.32% · +1.22% · +1.18% |
| + chốt 1/2 ở mục tiêu ×1,2 | 13485 | 30.6% | **+1.23%** | -1.80% | 12.6 | +0.098% | +2.01% → +0.47% | 2/10 | +1.18% · +1.32% · +1.24% |
| + cắt lỗ cứng −7% | 13500 | 30.3% | **+1.48%** | -1.81% | 12.5 | +0.118% | +2.44% → +0.56% | 2/10 | +1.52% · +1.60% · +1.31% |
| + chỉ khi giá trên EMA50 | 8335 | 30.2% | **+1.85%** | -1.88% | 12.8 | +0.144% | +2.93% → +0.75% | 3/10 | +1.79% · +2.40% · +1.36% |
| + chỉ khi thị trường TỐT | 7122 | 28.2% | **+1.51%** | -1.85% | 11.9 | +0.127% | +2.56% → +0.28% | 5/10 | +1.51% · – · – |
| + chỉ khi thị trường không XẤU | 10127 | 29.2% | **+1.54%** | -1.82% | 12.2 | +0.127% | +2.78% → +0.43% | 4/10 | +1.51% · +1.61% · – |
| + Bollinger thắt (độ rộng < 10%) | 7048 | 28.0% | **+1.10%** | -1.62% | 11.7 | +0.093% | +1.54% → +0.77% | 3/10 | +1.40% · +0.79% · +0.55% |

## Mốc so sánh
- Bắt Đáy (luật bot hiện tại): 2.877 lệnh, +1,80–1,90%/lệnh, giữ TB 18,8 phiên (+0,096%/phiên). Hạng A: +2,34% → +2,41% (train → test), 0/10 năm lỗ. Hạng A+: +5,21%.
- Phá đỉnh 3 phiên (TopInvest): +0,84%/lệnh, +1,16% → +0,47%, 4/10 năm lỗ.

**Kết luận:** Leostock là chiến lược theo xu hướng điển hình: chỉ ~30% lệnh thắng, trung vị −1,8%/lệnh, lãi nhờ vài lệnh chạy dài.
TB +1,49%/lệnh nhưng suy giảm mạnh ở giai đoạn test (+2,46% → +0,56%). Bắt Đáy hạng A ổn định hơn nhiều. Không đổi luật bot.
