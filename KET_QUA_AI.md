# Kết quả kiểm tra AI dự đoán nến

Cập nhật 13:37 07/12/2026 · dữ liệu ngày 2017-03-10 → 2026-12-04 · 173.121 mẫu · 71 đặc trưng.

**Cách kiểm tra:** cuốn chiếu (walk-forward) — học đến hết năm trước, đoán năm sau, AI không được nhìn trước tương lai.

**Cách đọc:** *Đúng* = % đoán đúng hướng. *Đoán bừa* = nếu luôn đoán theo phía xảy ra nhiều hơn trong năm đó. AI chỉ có giá trị khi *Đúng* cao hơn *Đoán bừa*. *Khi tự tin* = chỉ tính lúc xác suất ≥ 60% hoặc ≤ 40%. *Lãi khi mua* = lãi trung bình mỗi lần mua khi AI báo tăng ≥ 60% (đã trừ phí 0,25%), so với *Mua mọi lúc*.


## Nến kế tiếp (1 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 18.913 | **54%** | 53% | 6.552 | 58,9% | 0,84% | -0,13% |
| 2024 | 19.000 | **56,8%** | 55,5% | 4.645 | 61,6% | 0,9% | -0,17% |
| 2025 | 18.910 | **56,6%** | 54,5% | 5.644 | 61,6% | 0,7% | -0,16% |
| 2026 | 17.243 | **59,5%** | 58,5% | 5.513 | 66% | 0,29% | -0,3% |

## Xu hướng ngắn (5 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 18.913 | **48,6%** | 53,5% | 5.001 | 48,2% | 1,09% | 0,38% |
| 2024 | 19.000 | **50,7%** | 50,7% | 3.805 | 50,7% | 1,56% | 0,09% |
| 2025 | 18.910 | **49,1%** | 51,2% | 3.937 | 51,5% | 1,17% | 0,27% |
| 2026 | 16.939 | **54%** | 57,5% | 4.177 | 53,8% | 0,19% | -0,54% |

## Xu hướng dài (20 phiên)

| Năm | Số mẫu | Đúng | Đoán bừa | Khi tự tin (số lần) | Đúng khi tự tin | Lãi khi mua | Mua mọi lúc |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2023 | 18.913 | **46%** | 57,9% | 10.663 | 44,7% | 1,46% | 2,04% |
| 2024 | 19.000 | **50,1%** | 50,5% | 8.313 | 49% | 2,55% | 1% |
| 2025 | 18.910 | **51,7%** | 55,5% | 7.470 | 56,5% | 3,81% | 2,2% |
| 2026 | 15.799 | **51,1%** | 61,1% | 6.168 | 52,1% | -0,02% | -1,61% |

## Dự đoán mức % thay đổi

| Tầng | Năm | Sai số TB của AI | Sai số nếu đoán 0% | Đúng hướng |
|---|---|---:|---:|---:|
| Xu hướng ngắn (5 phiên) | 2023 | 3,68% | 3,52% | 49% |
| Xu hướng ngắn (5 phiên) | 2024 | 3,13% | 3,05% | 49,5% |
| Xu hướng ngắn (5 phiên) | 2025 | 3,78% | 3,69% | 48,9% |
| Xu hướng ngắn (5 phiên) | 2026 | 3,72% | 3,68% | 52% |
| Xu hướng dài (20 phiên) | 2023 | 8,3% | 6,94% | 44,5% |
| Xu hướng dài (20 phiên) | 2024 | 6,63% | 6,32% | 50,8% |
| Xu hướng dài (20 phiên) | 2025 | 8,55% | 8,48% | 52,3% |
| Xu hướng dài (20 phiên) | 2026 | 7,58% | 7,23% | 49,9% |

## Tín hiệu VSA: sau khi xuất hiện, giá đi đâu?

Mốc so sánh: mọi phiên bất kỳ, 5 phiên sau giá tăng 49,1% số lần; 20 phiên sau tăng 51,4%.

| Tín hiệu | Lý thuyết | Thực tế | Số lần | Tăng sau 5 phiên | Lãi TB 5 phiên | Tăng sau 20 phiên | Lãi TB 20 phiên |
|---|---|---|---:|---:|---:|---:|---:|
| No Demand | Giảm | Tăng | 2.406 | 52,5% | 0,28% | 51,8% | 1,23% |
| No Supply | Tăng | Giảm | 1.951 | 46,3% | 0,17% | 51,3% | 1,53% |
| Stopping Volume | Tăng | Không rõ | 337 | 49,9% | 0,72% | 62,6% | 6,23% |
| Selling Climax | Tăng | Không rõ | 47 | 51,1% | -1,06% | 61,7% | 1,19% |
| Buying Climax | Giảm | Giảm | 244 | 45,5% | -0,14% | 43,9% | 1,64% |
| Upthrust | Giảm | Không rõ | 1.144 | 50,2% | 0,65% | 51,8% | 1,88% |
| Spring / Shakeout | Tăng | Không rõ | 1.088 | 48,9% | 0,25% | 55,3% | 3,37% |
| Test | Tăng | Không rõ | 1.373 | 50,3% | 0,52% | 52,7% | 2,18% |
| Nỗ lực tăng | Tăng | Tăng | 3.321 | 51,2% | 1,18% | 53,6% | 3,23% |
| Nỗ lực giảm | Giảm | Tăng | 1.033 | 53% | 0,56% | 59,1% | 2,9% |

*Đây là công cụ học tập, không phải khuyến nghị đầu tư.*
