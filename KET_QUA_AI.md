# Kết quả kiểm tra AI dự đoán nến

Cập nhật 12:20 07/12/2026 · dữ liệu ngày 2017-03-10 → 2026-12-04 · 69.157 mẫu · 65 đặc trưng.

**Cách kiểm tra:** cuốn chiếu (walk-forward) — học đến hết năm trước, đoán năm sau, AI không được nhìn trước tương lai.

**Cách đọc:** *Đúng* = % đoán đúng hướng. *Đoán bừa* = nếu luôn đoán theo phía xảy ra nhiều hơn trong năm đó. AI chỉ có giá trị khi *Đúng* cao hơn *Đoán bừa*. *Khi tự tin* = chỉ tính lúc xác suất ≥ 60% hoặc ≤ 40%. *Lãi khi mua* = lãi trung bình mỗi lần mua khi AI báo tăng ≥ 60% (đã trừ phí 0,25%), so với *Mua mọi lúc*.


## Nến kế tiếp (1 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 7.470 | **54%** | 52,8% | 2.257 | 56% | 0,23% | -0,2% |
| 2024 | 7.500 | **54%** | 55% | 1.534 | 58,8% | 0,2% | -0,18% |
| 2025 | 7.470 | **53,8%** | 52,4% | 2.126 | 58,2% | 0,7% | -0,11% |
| 2026 | 6.810 | **57,7%** | 57,3% | 1.909 | 63,4% | 0,3% | -0,28% |

## Xu hướng ngắn (5 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 7.470 | **48,2%** | 51,4% | 2.989 | 47,8% | 0,05% | -0% |
| 2024 | 7.500 | **50,5%** | 50,8% | 1.844 | 47,9% | 0,16% | 0,06% |
| 2025 | 7.470 | **52,3%** | 54,1% | 2.259 | 54,6% | 1,48% | 0,58% |
| 2026 | 6.690 | **51,3%** | 57,1% | 1.986 | 54,6% | 0,51% | -0,47% |

## Xu hướng dài (20 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 7.470 | **46,9%** | 53,6% | 4.323 | 45,8% | 0,29% | 0,58% |
| 2024 | 7.500 | **49,6%** | 51,4% | 3.810 | 46,5% | 1,01% | 0,85% |
| 2025 | 7.470 | **52,8%** | 60,7% | 3.381 | 51,3% | 4,66% | 3,5% |
| 2026 | 6.240 | **51%** | 59,7% | 2.002 | 53,1% | -0,92% | -1,44% |

## Dự đoán mức % thay đổi

| Tầng | Năm | Sai số TB của AI | Sai số nếu đoán 0% | Đúng hướng |
|---|---|---:|---:|---:|
| Xu hướng ngắn (5 phiên) | 2023 | 2,95% | 2,82% | 49,6% |
| Xu hướng ngắn (5 phiên) | 2024 | 2,57% | 2,47% | 48,3% |
| Xu hướng ngắn (5 phiên) | 2025 | 3,54% | 3,47% | 51,6% |
| Xu hướng ngắn (5 phiên) | 2026 | 3,6% | 3,54% | 49,6% |
| Xu hướng dài (20 phiên) | 2023 | 6,32% | 5,48% | 45,2% |
| Xu hướng dài (20 phiên) | 2024 | 5,31% | 4,88% | 49,9% |
| Xu hướng dài (20 phiên) | 2025 | 8,34% | 8,23% | 54,9% |
| Xu hướng dài (20 phiên) | 2026 | 7,03% | 6,77% | 48,9% |

## Tín hiệu VSA: sau khi xuất hiện, giá đi đâu?

Mốc so sánh: mọi phiên bất kỳ, 5 phiên sau giá tăng 50,2% số lần; 20 phiên sau tăng 53,1%.

| Tín hiệu | Kỳ vọng | Số lần | Tăng sau 5 phiên | Lãi TB 5 phiên | Tăng sau 20 phiên | Lãi TB 20 phiên |
|---|---|---:|---:|---:|---:|---:|
| No Demand | Giảm | 2.262 | 55,3% | 0,71% | 53,8% | 1,29% |
| No Supply | Tăng | 1.938 | 48,6% | 0,05% | 52,2% | 1,23% |
| Stopping Volume | Tăng | 548 | 47,1% | -0,02% | 49,3% | 1,23% |
| Selling Climax | Tăng | 75 | 46,7% | -0,62% | 57,3% | 2,73% |
| Buying Climax | Giảm | 360 | 46,4% | 0,45% | 53,1% | 1,87% |
| Upthrust | Giảm | 1.788 | 49,8% | 0,42% | 53,1% | 1,81% |
| Spring / Shakeout | Tăng | 2.182 | 44,1% | -0,48% | 48,4% | 0,6% |
| Test | Tăng | 512 | 50,8% | 0,5% | 51,4% | 1,39% |
| Nỗ lực tăng | Tăng | 2.434 | 51,1% | 0,83% | 54,4% | 2,26% |
| Nỗ lực giảm | Giảm | 1.421 | 56,2% | 0,99% | 57,1% | 2,16% |

*Đây là công cụ học tập, không phải khuyến nghị đầu tư.*
