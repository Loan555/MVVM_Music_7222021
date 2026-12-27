# Zing API tester

Trang HTML đơn giản để thử các API Zing mà app dùng.

Zing chỉ cho phép CORS từ `https://zingmp3.vn`, nên trang này chạy qua một proxy nhỏ (`server.py`, chỉ cần Python 3, không phải cài thêm gì).

```
python3 server.py      # Windows: py server.py
```
Sau đó mở http://localhost:8765

- Bên trái: tải chart (bài hát / MV / album) hoặc search qua `ac.mp3.zing.vn`.
- Bấm vào một bài: chạy get-source, get-info, lyrics, recommend và streaming cũ, rồi hiện trình phát nếu có link.
- Ô "Gọi URL tuỳ ý" dùng để thử endpoint khác (chỉ cho các host Zing).
- Có thể chọn http hoặc https.

## NhacCuaTui

Chọn "Nguồn: NhacCuaTui" ở góc trên bên trái. Trang dùng API không chính thức `https://graph.nhaccuatui.com` (lấy từ web nhaccuatui.com). `server.py` tự thêm `?timestamp=` và các header `x-nct-*`.

- `GET /api/v1/playlist/charts`: tất cả chart kèm danh sách bài
- `GET /api/v1/search/song?keyword=..&pageindex=1&pagesize=50&correct=false`
- `GET /api/v1/song/detail/{key}`: `data.streamURL[]` có 128 / 320 / lossless, mỗi mục có `onlyVIP`
- `GET /api/v1/song/lyric/detail?songKey={key}`
- `GET /api/v1/song/similar/{key}`

Chỉ phát các link có `onlyVIP: false`. Link stream hết hạn sau một thời gian (tham số `e=`), nên cần lấy lại `song/detail` trước khi phát.

## Zing

Cần mạng Việt Nam, nếu không Zing trả về "not available in your country" và `source` rỗng.
