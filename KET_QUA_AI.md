# Kết quả kiểm tra AI dự đoán nến

Cập nhật 14:14 07/12/2026 · dữ liệu ngày 2017-03-10 → 2026-12-04 · 271.290 mẫu · 71 đặc trưng.

**Cách kiểm tra:** cuốn chiếu (walk-forward) — học đến hết năm trước, đoán năm sau, AI không được nhìn trước tương lai.

**Cách đọc:** *Đúng* = % đoán đúng hướng. *Đoán bừa* = nếu luôn đoán theo phía xảy ra nhiều hơn trong năm đó. AI chỉ có giá trị khi *Đúng* cao hơn *Đoán bừa*. *Khi tự tin* = chỉ tính lúc xác suất ≥ 60% hoặc ≤ 40%. *Lãi khi mua* = lãi trung bình mỗi lần mua khi AI báo tăng ≥ 60% (đã trừ phí 0,25%), so với *Mua mọi lúc*.


## Nến kế tiếp (1 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 29.511 | **54,1%** | 53,1% | 10.450 | 59,9% | 0,93% | -0,12% |
| 2024 | 29.707 | **58,6%** | 56,2% | 7.743 | 65,2% | 1,13% | -0,18% |
| 2025 | 29.610 | **56,4%** | 54,7% | 8.573 | 61% | 0,1% | -0,15% |
| 2026 | 26.998 | **59,9%** | 59,5% | 9.246 | 67,6% | 0,89% | -0,3% |

## Xu hướng ngắn (5 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 29.511 | **49,9%** | 53,5% | 6.979 | 48,3% | 0,26% | 0,43% |
| 2024 | 29.707 | **51,2%** | 51,3% | 6.996 | 48,6% | 0,57% | 0,05% |
| 2025 | 29.610 | **50,7%** | 50,9% | 6.356 | 52,6% | 1,08% | 0,32% |
| 2026 | 26.522 | **52,9%** | 58,1% | 6.036 | 56,3% | 0,12% | -0,54% |

## Xu hướng dài (20 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 29.511 | **46,4%** | 58,1% | 14.718 | 45,4% | 1,09% | 2,18% |
| 2024 | 29.707 | **51%** | 50,4% | 13.557 | 48,8% | 2,66% | 0,9% |
| 2025 | 29.610 | **49,9%** | 54,9% | 11.937 | 53,8% | 3,3% | 2,37% |
| 2026 | 24.737 | **49,4%** | 61,7% | 9.498 | 46,3% | -0,53% | -1,56% |

## Dự đoán mức % thay đổi

| Tầng | Năm | Sai số TB của AI | Sai số nếu đoán 0% | Đúng hướng |
|---|---|---:|---:|---:|
| Xu hướng ngắn (5 phiên) | 2023 | 3,86% | 3,74% | 48,8% |
| Xu hướng ngắn (5 phiên) | 2024 | 3,28% | 3,16% | 50% |
| Xu hướng ngắn (5 phiên) | 2025 | 4% | 3,92% | 49,5% |
| Xu hướng ngắn (5 phiên) | 2026 | 3,79% | 3,77% | 52,2% |
| Xu hướng dài (20 phiên) | 2023 | 8,55% | 7,33% | 43,8% |
| Xu hướng dài (20 phiên) | 2024 | 6,98% | 6,62% | 51,1% |
| Xu hướng dài (20 phiên) | 2025 | 9,3% | 8,99% | 49,4% |
| Xu hướng dài (20 phiên) | 2026 | 7,81% | 7,39% | 49,2% |

## Tín hiệu VSA: sau khi xuất hiện, giá đi đâu?

Mốc so sánh: mọi phiên bất kỳ, 5 phiên sau giá tăng 48,4% số lần; 20 phiên sau tăng 50,8%.

| Tín hiệu | Lý thuyết | Thực tế | Số lần | Tăng sau 5 phiên | Lãi TB 5 phiên | Tăng sau 20 phiên | Lãi TB 20 phiên |
|---|---|---|---:|---:|---:|---:|---:|
| No Demand | Giảm | Tăng | 3.694 | 50,6% | 0,18% | 50,7% | 1,04% |
| No Supply | Tăng | Giảm | 2.968 | 46,2% | 0,23% | 51,4% | 1,77% |
| Stopping Volume | Tăng | Không rõ | 561 | 48,3% | 0,64% | 59,9% | 6,06% |
| Selling Climax | Tăng | Giảm | 92 | 44,6% | -1,1% | 53,3% | 0,82% |
| Buying Climax | Giảm | Giảm | 492 | 43,5% | 0,24% | 45,7% | 2% |
| Upthrust | Giảm | Không rõ | 1.830 | 49,8% | 0,68% | 50,5% | 1,98% |
| Spring / Shakeout | Tăng | Không rõ | 1.645 | 48% | 0,18% | 53,8% | 3,02% |
| Test | Tăng | Không rõ | 2.049 | 48,9% | 0,47% | 52,8% | 2,14% |
| Nỗ lực tăng | Tăng | Không rõ | 5.186 | 50,3% | 1,19% | 52,7% | 3,27% |
| Nỗ lực giảm | Giảm | Tăng | 1.503 | 53,6% | 0,77% | 57,8% | 3,03% |

*Đây là công cụ học tập, không phải khuyến nghị đầu tư.*
