# BOT TRADER AI VIP V13 — Robot EA / 4 Spider Scanner

## Nâng cấp từ V12 trên iPhone
1. Giải nén ZIP trong ứng dụng Tệp. Mở thư mục `bot_trader_v13`.
2. Vào repository GitHub đang sử dụng, tải nội dung thư mục vào thư mục gốc (không tải nguyên ZIP hoặc tạo thêm thư mục bao ngoài). Commit changes. Đặc biệt cần đủ `selector.py`, `alerts.py`, `bot.py`, `dashboard.html`, `Dockerfile` và các mô-đun V12 còn lại.
3. Trên Render, mở dịch vụ đang dùng > Manual Deploy > Deploy latest commit. Giữ cấu hình nguồn dữ liệu, API key, mật khẩu, BOT_DB và các biến môi trường hiện có. Không đưa token vào GitHub. Kiểm tra `/health` báo version 13.0. Tải lại Safari.
4. Nếu đang dùng TradingView, giao thức Pine 11.0 không đổi. Twelve Data vẫn lấy nến M1/M5 mỗi 5 phút cho một mã đang theo dõi. Không cần PC/VPS riêng; Render Free có thể ngủ và mất dữ liệu tạm khi deploy lại. Dùng lưu trữ bền nếu cần giữ thống kê qua lần khởi động.

## Cách Robot EA chọn tín hiệu
- Tèo: EMA Trend Pullback, Supertrend + ADX; Bin: SMC + ICT, Breakout + Retest; Bo: Bollinger Bands + RSI, Price Action; Thắng: VWAP Scalping. Bảy phương pháp và sổ tín hiệu riêng giữ nguyên.
- Robot tổng hợp phiếu của bảy phương pháp theo nến M5 đã đóng. Cần ít nhất ba phương pháp cùng hướng và không có phiếu ngược. Ít nhất hai nhện khác nhau phải có phương pháp cùng hướng đạt chuẩn lịch sử: 50 mẫu đã kết thúc trở lên, tỷ lệ TP1 ≥65%, cận dưới Wilson 95% >50%. Xếp hạng theo cận dưới Wilson, không cộng hay lấy trung bình tỷ lệ thắng để dự đoán lệnh mới. Tín hiệu tiếp theo của cùng mã cách tín hiệu trước ít nhất 60 phút. Không báo khi mất dữ liệu, chưa đủ mẫu hoặc xung đột.
- Lịch sử lấy tối đa 5.000 nến đã lưu trước nến quyết định, phân theo cùng mã, phương pháp và hướng BUY/SELL. Đánh giá TP1 1R trước SL 1R trong 12 nến M5 sau điểm vào; chỉ lấy cửa sổ đã hết 12 nến, không chồng lấn trong cùng phương pháp/hướng. Nếu nến chạm cả hai, tính SL trước. Timeout tính không thắng, gián đoạn trước khi xác định kết quả bị loại. Chưa tính phí/spread/slippage. Đây là tỷ lệ chạm TP1 quan sát trên mẫu, KHÔNG phải xác suất thắng lệnh mới hay tỷ lệ lãi ròng của kế hoạch TP1–3. Các ngưỡng chỉ là cấu hình thử nghiệm, chưa tối ưu hay kiểm định ngoài mẫu.
- Khi đạt chuẩn, robot báo BUY/SELL và Entry, SL, TP1, TP2, TP3; ví ảo chỉ mở theo plan đã qua bộ lọc (còn phụ thuộc giới hạn quản lý vốn). Nhật ký lưu SQLite `ea_alerts`. Chỉ báo lịch sử V12 vẫn được dùng nếu còn dữ liệu; alert V12 không được phát lại bởi robot V13. Chưa có đủ lịch sử thì chờ tích lũy; không tạo tỷ lệ giả. Bảng thống kê tổng cũ có cách gộp BUY/SELL khác với bộ lọc mới.
- Giao diện: mục ROBOT EA, xếp hạng phương pháp, lý do WAIT, lịch sử báo lệnh. Robot tự mở bảng thông báo, bật âm báo ở Cài đặt hoặc bật đọc lệnh tự động trong bảng robot. Âm thanh và giọng nói phụ thuộc Safari, chỉ khi app đang mở; trình xem HTML cục bộ là demo.

## Thông báo Telegram tùy chọn (khi khóa iPhone)
1. Cài Telegram trên iPhone, tạo bot qua @BotFather. Không chia sẻ token. Mở chat với bot và bấm Start.
2. Xác định chat ID riêng của bạn bằng Telegram Bot API `getUpdates` sau khi gửi tin nhắn cho bot (xem https://core.telegram.org/bots/api#getupdates). Không gửi token cho người khác, không đăng lên GitHub; nếu lộ thì thu hồi và tạo token mới.
3. Render > Environment: đặt `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` (ID số của chat). Redeploy. Không có hai biến này thì chỉ thông báo trong app.
4. Robot gửi tin khi có lệnh đạt chuẩn; không gửi lệnh cũ. Máy chủ kiểm tra hàng đợi mỗi 5 giây, bỏ thông báo quá 10 phút. Mỗi thông báo chỉ thử gửi một lần để tránh lặp khi lỗi kết nối không xác định. Trạng thái `sent`, `failed`, `expired`, `attempting`, `in_app` hoặc `pending` nằm trong nhật ký; trạng thái Twelve Data trên dashboard có thể cập nhật theo lượt quét tiếp theo. Để nhận khi khóa màn hình, bật thông báo Telegram trong iOS. Cần máy chủ hoạt động, Internet và cấu hình Telegram đúng. Chưa kết nối Telegram thực tế.

## Kiểm thử và giới hạn
`python -m unittest discover -q` — 52 bài Python đã đạt; `node --check` cho JavaScript. Dữ liệu giả lập chỉ dùng kiểm thử logic. Chưa backtest tỷ lệ thắng thực, chưa kiểm tra API/Telegram thật, chưa triển khai Render và chưa kiểm tra trên iPhone vật lý. Không có giao dịch thật hoặc kết nối MT5. Xem HUONG_DAN_V12.md cho các chức năng còn lại; quy tắc chọn lệnh V13 thay cho đồng thuận đơn thuần V12.
