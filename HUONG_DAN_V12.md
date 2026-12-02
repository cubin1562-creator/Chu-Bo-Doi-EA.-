# BOT TRADER AI VIP – V12 / 4 nhện / 7 chiến lược / Paper Trading

## Cập nhật app trên iPhone
1. Giải nén ZIP trong Tệp, mở thư mục bot_trader_v12.
2. Tải các file bên trong lên **gốc** repository hiện tại https://github.com/cubin1562-creator/aurum-signal/upload/main (không tải ZIP, không thêm thư mục bao ngoài). Commit changes. Tải cả spiders.py, bot.py, feed.py, strategies.py, dashboard.html, Dockerfile và các file còn lại. Xóa test_v5.py và test_v6.py cũ khỏi repository (chúng kiểm tra phương pháp đã bỏ). Không xóa dữ liệu ví paper_v10.sqlite3 nếu muốn giữ ví hiện tại.
3. Render > dịch vụ đang dùng > Manual Deploy > Deploy latest commit. Giữ DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY, SINGLE_PORT=1, DASHBOARD_USER, DASHBOARD_PASSWORD (ít nhất 16 ký tự). Không đưa bí mật vào GitHub. Không cần MT5 hoặc tài khoản sàn. Có thể xóa các biến MT5_BRIDGE_TOKEN cũ và file mt5_bridge.py/account_readonly.py cũ khỏi repo; Dockerfile mới không dùng chúng và server không có endpoint MT5.
4. Mở lại URL cũ trong Safari, tải lại. /health phải báo version 12.0, mode PAPER_ONLY. Nếu WAIT DATA, kiểm tra Logs và quyền API cho mã đang chọn. Không có giá mới thì không tự mở lệnh.

## V12 — 4 nhện, nhật ký riêng
- Tèo: EMA Trend Pullback + Supertrend/ADX (M5).
- Bin: SMC/ICT (M1/M5/M15) + Breakout/Retest (M5).
- Bo: Bollinger Bands/RSI + Price Action (M5).
- Thắng: VWAP (M1/M5).
- Server lưu từng tín hiệu độc lập theo mã và phương pháp (SQLite spider_trades). Mỗi phương pháp tối đa một tín hiệu đang mở, không cần đồng thuận toàn bot. Giao diện hiển thị xu hướng tham chiếu, chỉ báo, phiếu BUY/SELL/WAIT/N/A, giờ nến, Entry/SL/TP1–3 và tiến độ chạm mức. Nhóm có cả BUY và SELL được ghi MIXED.
- Mỗi nến M5 đóng cập nhật tín hiệu; app đọc lại server 5 giây/lần khi đang mở. 4 nhện dùng chung dữ liệu để tiết kiệm API; không quét 30 mã đồng thời, không đánh giá M1 mỗi phút. Khi ví ảo có vị thế, server ưu tiên mã của vị thế đó. Đổi mã có thể khiến tín hiệu cũ không được theo dõi liên tục.
- Mức SL 1,5 ATR, TP 1R/2R/3R cho từng phương pháp. Không mở lại cùng nến thoát, ưu tiên SL nếu cùng nến chạm cả TP/SL, GAP nếu không nhận được nến liên tiếp. Không phải giá thực khớp, không tính tiền vào ví. Bot tổng vẫn dùng đồng thuận 3 phương pháp cho ví ảo.
- Nhật ký riêng tối đa 100 tín hiệu gần nhất cho mã đang xem; không phải backtest. Dữ liệu cũ hoặc mất kết nối không được hiển thị như tín hiệu mới. Render Free có thể ngủ, lưu trữ tạm có thể mất khi triển khai lại. Muốn liên tục cần hosting luôn hoạt động và hạn mức API phù hợp.
- Pine vẫn dùng giao thức webhook 11.0 tương thích V11; không cần đổi alert V11 nếu đang chạy đúng. API /health báo 12.0.
- Kiểm thử: 46 test Python, kiểm tra cú pháp JavaScript; chưa thử trên máy chủ thật hoặc iPhone vật lý.

## Bảy phương pháp thay thế toàn bộ phương pháp cũ
| Phương pháp | Điều kiện thử nghiệm |
|---|---|
| EMA Trend Pullback | M5 EMA20/50, nến hồi chạm EMA20 và đóng theo xu hướng |
| SMC + ICT M1, M5, M15 | Cấu trúc swing xác nhận M1/M15 đồng hướng, M5 quét thanh khoản rồi phá cấu trúc kèm displacement và FVG. Chỉ là quy tắc OHLC, không chứng minh dòng lệnh tổ chức. |
| VWAP Scalping M1, M5 | Retest VWAP cùng hướng trên M1 và M5; HLC3 có trọng số volume nguồn, reset 00:00 UTC; thiếu volume hoặc thiếu nến từ đầu phiên thì N/A. Volume có thể là tick volume tùy nguồn, không phải volume toàn thị trường Forex. |
| Bollinger Bands + RSI | M5 BB20 ±2 độ lệch chuẩn, RSI14 30/70, quay vào dải, ADX dưới 25 |
| Breakout + Retest | M5 phá vùng 20 nến, kiểm tra lại trong 1–3 nến với dung sai ATR |
| Price Action | M5 Engulfing hoặc Pin bar gần hỗ trợ/kháng cự 20 nến |
| Supertrend + ADX | M5 Supertrend 10/3, ADX14 từ 25 và DMI cùng hướng |

Mỗi phương pháp có một phiếu BUY/SELL/WAIT/N/A. Bot tổng hợp chỉ phát kế hoạch nếu ít nhất 3 phương pháp cùng hướng và không có phiếu ngược; WAIT là không có tín hiệu, N/A là thiếu dữ liệu. Đây là lựa chọn cấu hình thử nghiệm, không phải ngưỡng đã tối ưu hoặc xác suất thắng. SL giữ 1,5 ATR M5 (vàng tối thiểu 0,5 USD); TP1/2/3 giữ 1R/2R/3R.

Twelve Data: mỗi 5 phút lấy M5 (300 nến) và M1 (1500 nến) cho một mã; M15 tổng hợp từ 3 nến M5 đầy đủ. M1 được kiểm tra ở thời điểm nến M5 đóng, không quét/tạo lệnh riêng từng phút. Cần 60 nến M5 liên tục, 30 nến M1/M15 liên tục cho phần tương ứng. Mỗi ngày khoảng 576 yêu cầu nếu chạy đủ 24 giờ một mã; giới hạn nội bộ 700/ngày và 6/phút, hạn mức/quyền thực tùy gói. Nếu M1 không lấy được, hai phương pháp đa khung là N/A; không tạo dữ liệu giả.

TradingView (tùy chọn): thay Pine V10 bằng tradingview.pine V11, tạo lại alert M5 (Any alert() function call), giữ token webhook bí mật. Pine gửi OHLCV M5 và các nến M1 đã đóng trong M5; server tính 7 chiến lược. Webhook V10 không tương thích. Cần tích lũy tối thiểu 60 M5, 30 M15 cho SMC, và đủ nến kể từ đầu ngày UTC cho VWAP. Chưa biên dịch Pine trực tiếp trên TradingView hoặc thử webhook thật. Không bắt buộc TradingView khi dùng Twelve Data.

## Tài khoản mô phỏng
- Một ví USD chung, 10.000 USD mỗi ngày theo múi giờ Việt Nam. Reset lúc server xử lý lần đầu sau 00:00; số dư ngày trước không chuyển sang ngày mới. Lệnh còn mở được định giá theo nến cuối đã quan sát, không giả định đã khớp tại 00:00. Báo cáo ngày liền trước lưu cùng ví.
- Mở BUY/SELL khi có plan hợp lệ từ nến M5 xác nhận, giá đóng nến là giá vào giả định. Không mở lại trên cùng nến; chỉ có một vị thế. Khi giữ vị thế, vòng quét ưu tiên mã đó kể cả người dùng chọn mã khác. Các mức TP 1R/2R/3R đóng 1/3 khối lượng lần lượt; SL đóng toàn bộ phần còn lại. Nếu một nến chạm SL lẫn TP, tính SL trước; khi giá mở vượt SL, dùng giá mở bất lợi. Nếu thiếu nến liên tục, thoát mô phỏng ở giá mở nến tiếp theo nhận được và đánh dấu GAP. Không giả lập đường giá đã mất.
- Rủi ro mục tiêu 0,5% số dư mỗi lệnh (bao gồm phí giả định); không đòn bẩy, khối lượng phân số và giá trị danh nghĩa tối đa theo số dư. Dừng mở lệnh khi số dư <= 9.800 USD; lỗ thực tế mô phỏng có thể vượt ngưỡng do gap. Phí giả định 0,01% giá trị danh nghĩa mỗi lượt mở/đóng; chưa mô hình hóa đầy đủ spread, slippage, swap, tick size hoặc phí thực của sàn.
- Lãi/lỗ thực hiện = số dư hiện tại trừ 10.000 USD (đã trừ phí giả định); floating theo giá đóng nến mới nhất, equity = số dư + floating, lãi/lỗ tổng ngày = equity - 10.000. Nếu giá quá cũ, equity/floating/tổng ngày để trống. Tỷ lệ thắng ảo = số vị thế đóng có P/L ròng dương / số vị thế đã đóng. Không tính phần trăm khi chưa có vị thế đóng. Nhật ký tối đa 100 sự kiện gần nhất trong ngày. Mức giá, khối lượng và kết quả chỉ là mô phỏng.
- Các mã USD quote, USD base và cổ phiếu/ETF USD trong catalog hỗ trợ P/L quy đổi đơn giản. Cặp chéo EUR/JPY và GBP/JPY vẫn xem chỉ báo nhưng chưa tự đặt lệnh mô phỏng vì thiếu tỷ giá quy đổi USD. Đồng HG1 và dầu dùng đơn vị giá giả định, không mô phỏng hợp đồng futures thật.
- Bảng tỷ lệ thắng được tính lại từ dữ liệu chiến lược V11 (TP1 trước SL trong 12 nến M5, tối thiểu 50 mẫu); cơ sở dữ liệu tín hiệu mới, không trộn thống kê V10. Đây không phải xác suất thắng tương lai và khác tỷ lệ thắng của ví ảo. Không sinh số liệu giả trong chế độ thật. Robot chính, 4 nhện, 30 mã và dashboard V8/V9 được giữ.
- SQLite lưu ví trong cùng thư mục dữ liệu với bot. Render Free tự ngủ, có thể mất toàn bộ dữ liệu khi restart/redeploy. Muốn lưu bền cần persistent disk phù hợp và cấu hình BOT_DB trỏ vào đó; chưa triển khai hoặc mua dịch vụ thay người dùng. Không bảo đảm 24/24 với gói miễn phí. Một mã được quét mỗi lần; dữ liệu từng mã tùy quyền Twelve Data.

## Kiểm thử
`python -m unittest -q` — 39 bài, gồm kiểm tra TP chia phần, SELL, SL ưu tiên, duplicate, reset, gap, dữ liệu cũ, giới hạn danh nghĩa và lỗ ngày. Chưa xác nhận API thật, chưa kiểm thử trên iPhone vật lý hoặc giao dịch thực tế; chưa backtest hiệu quả chiến lược.
