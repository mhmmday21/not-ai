# NOT AI sunucusu

Sunucu iPhone ve Apple Watch’tan gelen soruları OpenAI Responses API’ye iletir. Sunucuya yalnızca NOT AI ekranından gönderilen soru iletilir.

## Render’da HTTPS yayını

Bu klasördeki `render.yaml` ve `server.py` dosyalarını bağlı bir Git deposunun köküne yerleştirin. Render’da depoyu bir Blueprint olarak bağlayın. Kurulumda API projenizde kullanılabilen bir metin modelini `OPENAI_MODEL` olarak seçin. `OPENAI_API_KEY` değerini Render’ın ortam değişkenleri ekranında girin. Render, `NOT_AI_TOKEN` erişim kodunu üretecektir.

Yayın tamamlanınca `GET /health` hizmetin erişilebilirliğini kontrol eder. NOT AI ekranına tam HTTPS adresini (`https://alan-adi/ask`) ve `NOT_AI_TOKEN` değerini girin. Kod, ilk başarılı isteğin ardından cihazın Anahtar Zinciri’ne kaydedilir.

## Yerel çalışma

`OPENAI_API_KEY`, `OPENAI_MODEL` ve en az 32 karakterlik `NOT_AI_TOKEN` değerlerini ortamda tanımlayın. `python3 server.py` komutu varsayılan olarak `127.0.0.1:8787` üzerinde çalışır. iPhone ve Apple Watch bağlantısı için güvenilir TLS sertifikasına sahip bir ters vekil kullanın.
