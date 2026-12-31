# Lisanslar

Bu paketin kodu MIT lisansıyla dağıtılır. SlaytFilm'in kodu pakete kopyalanmadı. Geçiş, filtre ve şablon adları, sessizlik bulma yöntemi ve telifsiz medya listesi SlaytFilm'den uyarlandı.

> SlaytFilm: MIT License. Copyright (c) 2026 purkusur-pixel and SlaytFilm contributors.
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Pakette olmayan, kullanıcının bilgisayarına resmi kaynağından inen parçalar

| Parça | Lisans | Nereden |
|---|---|---|
| imageio-ffmpeg | BSD-2-Clause | PyPI |
| FFmpeg 9.0.2 (imageio-ffmpeg içinde, ayrı program olarak çalıştırılır) | GPL-3.0 veya sonrası. x264, x265 ve sürüm 3 seçenekleriyle derlenmiş | PyPI. Kaynak kodu: https://ffmpeg.org |
| sherpa-onnx | Apache-2.0 | PyPI |
| Whisper ses modelleri (OpenAI) | MIT | github.com/k2-fsa/sherpa-onnx, asr-models |
| Silero VAD | MIT | github.com/k2-fsa/sherpa-onnx, asr-models |
| resvg_py (SVG çizimi) | MIT. Çizim motoru resvg: Apache-2.0 veya MIT, eski sürümlerinde MPL-2.0 | PyPI |
| Pillow | MIT-CMU | PyPI |
| NumPy | BSD-3-Clause ve ek bileşenleri | PyPI |
| pypdf (PDF içindeki görselleri çıkarma) | BSD-3-Clause | PyPI |

## Dağıtırken

- **Yalnız `.evrenskill` dosyasını dağıtmak** FFmpeg dağıtmak sayılmaz, çünkü dosyanın içinde FFmpeg yoktur.
- **FFmpeg'i bir kurulum dosyasının içine koymak** GPL yükümlülüğü doğurur: GPL metni eklenmeli, o sürümün tam kaynak kodu ve derleme ayarları sunulmalıdır. Koşulları yerine getirmek istemiyorsanız FFmpeg'i kurulum dosyasına koymayın.
- H.264 ve AAC bazı ülkelerde patentlidir. Kişisel kullanım dışında, büyük ölçekli ticari dağıtımda ayrıca değerlendirilmelidir.
- Kütüphaneden inen müzik, video ve fotoğrafların her birinin kendi lisansı vardır (kamu malı, CC0 veya CC BY). CC BY olanlarda ad vermek zorunludur; `slayt_video` satırı jeneriğe kendisi yazar, diğer araçlarda satır sonuçta gösterilir.

Bu sayfa hukuki görüş değildir.
