# Modeli Blender'da elle değiştirme

`.blend` dosyasına çift tıklayın. **Boşluk** tuşu yürüyüşü oynatır ve durdurur. **Ctrl+Z** geri alır, **Ctrl+S** kaydeder.

| Ne değişecek | Nasıl |
|---|---|
| Giysi, saç, ten rengi | Parçaya tıklayın, sağdaki **Malzeme** sekmesinde **Base Color**. Ten rengi **Gövde** nesnesindeki **Renk** boyasından gelir; en kolayı sohbetten istemektir. |
| Bir parçayı gizlemek | Sağ üst listede göz ve kamera simgesine tıklayın. |
| Giysinin biçimi | Parçaya tıklayın, **Tab**, üstten **Sculpt Mode** ve **Grab** fırçası. Bitince yine **Object Mode**. |
| Kol, baş, gövde duruşu | İskelete tıklayın, **Ctrl+Tab** ile **Pose Mode**, kemiği seçin, **R** ile döndürün, **I** ile o kareye kaydedin. |
| Ayakların basacağı yer | Aynı kipte `LeftFootIK` veya `RightFootIK` kemiğini **G** ile taşıyın, **I** ile kaydedin. Diz kendiliğinden bükülür. |
| Yerinde yürüsün | **Pose Mode**, `Yol` kemiği, **Graph Editor** içinde Location eğrilerini seçip **X** ile silin. |
| Kamera | Sayısal tuş takımında **0** kameradan bakar. |

Kaydettikten sonra sohbete "bu dosyada saçı uzat" gibi yazabilirsiniz. Değişiklik yeni bir dosyaya yazılır, sizin dosyanız korunur.

## Çizgi film ve masal dosyası

- Üstteki sahne listesinden (**Scene**) **Sahne 1**, **Sahne 2** … ve **Film** seçilir. **Film** bütün sahneleri sırayla birleştirir; seçip **Render > Render Animation** ile yeniden çizdirin.
- Karakter boş nesnelerle bağlıdır: `Omuz L`, `Dirsek L`, `Kafa`, `Kalça L` gibi nesneyi seçip **R**, **Y** ile döndürün, **I** ile kaydedin.
- Renk: parçayı seçin, **Malzeme** sekmesindeki renk geçişini değiştirin. Aynı malzemeyi kullanan parçalar birlikte değişir.
- Altyazı: yazı nesnesini seçip **Tab** ile düzenleyin. Kontur ayrı nesnedir, ikisini de değiştirin.
