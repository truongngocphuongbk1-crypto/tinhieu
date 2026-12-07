# Kết quả kiểm tra AI dự đoán nến

Cập nhật 13:17 07/12/2026 · dữ liệu ngày 2017-03-10 → 2026-12-04 · 110.979 mẫu · 71 đặc trưng.

**Cách kiểm tra:** cuốn chiếu (walk-forward) — học đến hết năm trước, đoán năm sau, AI không được nhìn trước tương lai.

**Cách đọc:** *Đúng* = % đoán đúng hướng. *Đoán bừa* = nếu luôn đoán theo phía xảy ra nhiều hơn trong năm đó. AI chỉ có giá trị khi *Đúng* cao hơn *Đoán bừa*. *Khi tự tin* = chỉ tính lúc xác suất ≥ 60% hoặc ≤ 40%. *Lãi khi mua* = lãi trung bình mỗi lần mua khi AI báo tăng ≥ 60% (đã trừ phí 0,25%), so với *Mua mọi lúc*.


## Nến kế tiếp (1 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 12.194 | **54%** | 53% | 3.945 | 58,2% | 0,58% | -0,16% |
| 2024 | 12.250 | **57,4%** | 55,8% | 2.875 | 63,3% | 0,74% | -0,18% |
| 2025 | 12.193 | **55,4%** | 53,7% | 3.598 | 59,2% | 0,51% | -0,14% |
| 2026 | 11.115 | **58,7%** | 58,1% | 3.645 | 64,8% | 0,54% | -0,29% |

## Xu hướng ngắn (5 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 12.194 | **50,3%** | 52,5% | 4.061 | 48,5% | 0,47% | 0,22% |
| 2024 | 12.250 | **51,2%** | 51,1% | 2.838 | 49,9% | 0,77% | 0,04% |
| 2025 | 12.193 | **51%** | 52,3% | 3.765 | 53,3% | 1,2% | 0,42% |
| 2026 | 10.919 | **52,6%** | 57,4% | 2.174 | 53% | 0,29% | -0,49% |

## Xu hướng dài (20 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 12.194 | **45,5%** | 56,6% | 7.156 | 44,4% | 0,74% | 1,43% |
| 2024 | 12.250 | **50,3%** | 50,2% | 5.156 | 48% | 1,18% | 0,75% |
| 2025 | 12.193 | **53,5%** | 57,9% | 4.822 | 55,7% | 3,94% | 2,85% |
| 2026 | 10.184 | **50,1%** | 60,5% | 4.134 | 48,1% | -0,98% | -1,46% |

## Dự đoán mức % thay đổi

| Tầng | Năm | Sai số TB của AI | Sai số nếu đoán 0% | Đúng hướng |
|---|---|---:|---:|---:|
| Xu hướng ngắn (5 phiên) | 2023 | 3,33% | 3,2% | 50% |
| Xu hướng ngắn (5 phiên) | 2024 | 2,91% | 2,81% | 50% |
| Xu hướng ngắn (5 phiên) | 2025 | 3,67% | 3,59% | 50,3% |
| Xu hướng ngắn (5 phiên) | 2026 | 3,64% | 3,58% | 51,1% |
| Xu hướng dài (20 phiên) | 2023 | 7,26% | 6,22% | 44,8% |
| Xu hướng dài (20 phiên) | 2024 | 6,17% | 5,71% | 50% |
| Xu hướng dài (20 phiên) | 2025 | 8,59% | 8,43% | 52,7% |
| Xu hướng dài (20 phiên) | 2026 | 7,47% | 6,99% | 49,2% |

## Tín hiệu VSA: sau khi xuất hiện, giá đi đâu?

Mốc so sánh: mọi phiên bất kỳ, 5 phiên sau giá tăng 49,4% số lần; 20 phiên sau tăng 51,6%.

| Tín hiệu | Lý thuyết | Thực tế | Số lần | Tăng sau 5 phiên | Lãi TB 5 phiên | Tăng sau 20 phiên | Lãi TB 20 phiên |
|---|---|---|---:|---:|---:|---:|---:|
| No Demand | Giảm | Tăng | 1.575 | 53,5% | 0,3% | 52,5% | 1,11% |
| No Supply | Tăng | Giảm | 1.206 | 44,6% | -0,11% | 50,9% | 1,23% |
| Stopping Volume | Tăng | Giảm | 194 | 46,4% | 0,26% | 64,2% | 5,79% |
| Selling Climax | Tăng | Ít mẫu | 25 | 64% | 1,71% | 80% | 4,93% |
| Buying Climax | Giảm | Không rõ | 121 | 50,4% | 1,43% | 48,8% | 2,55% |
| Upthrust | Giảm | Không rõ | 744 | 48,4% | 0,35% | 50,9% | 1,4% |
| Spring / Shakeout | Tăng | Không rõ | 689 | 51,2% | 0,54% | 55,4% | 2,9% |
| Test | Tăng | Không rõ | 885 | 48,9% | 0,4% | 51,9% | 1,89% |
| Nỗ lực tăng | Tăng | Tăng | 2.061 | 51,7% | 1,25% | 53,7% | 3,03% |
| Nỗ lực giảm | Giảm | Tăng | 670 | 54,9% | 0,79% | 61,2% | 2,94% |

*Đây là công cụ học tập, không phải khuyến nghị đầu tư.*
