"""Interface translations. Turkish source strings are the keys; c() returns the text in the selected menu language."""
import ctypes

TR, EN = "tr", "en"
DILLER = {TR: "Türkçe", EN: "English"}
_secili = TR

INGILIZCE = {
    # toolbar
    "Akıllı Kalem": "Smart Pen", "Fare": "Mouse", "Akıllı yazı": "Smart write", "Kalem": "Pen", "Fosforlu": "Highlighter",
    "Şekil": "Shape", "Silgi": "Eraser", "Taşı": "Move", "Kapat": "Close",
    "Alttaki programları kullan (Esc). Kalem ile fare arasında geçiş: Ctrl+Alt+K": "Use the programs underneath (Esc). Switch between pen and mouse: Ctrl+Alt+K",
    "Fareyle yaz, düzgün yazıya dönüşsün": "Write with the mouse and get neat handwriting",
    "Serbest çizim": "Freehand drawing",
    "Yazının altını ya da üstünü boya": "Highlight or underline",
    "Çizgi, ok, dikdörtgen, daire, üçgen. Shift: düzgün çizer": "Line, arrow, rectangle, ellipse, triangle. Shift: perfect proportions",
    "Öğenin bütününü ya da yalnızca değdiğin yeri siler. Tekerlek silgi boyunu değiştirir": "Erases a whole item or only the part you touch. The wheel changes the eraser size",
    "Öğeyi sürükle. Yazıda fare tekerleği boyu değiştirir": "Drag an item. On text, the mouse wheel changes its size",
    "Geri al (Ctrl+Z)": "Undo (Ctrl+Z)", "Yinele (Ctrl+Y)": "Redo (Ctrl+Y)",
    "Zemin: ekran, beyaz tahta, kara tahta": "Background: screen, whiteboard, blackboard",
    "Hepsini temizle (geri alınabilir)": "Clear everything (can be undone)",
    "Ekranı resim olarak kaydet": "Save the screen as a picture", "Ayarlar ve alıştırma": "Settings and practice",
    # shapes and eraser
    "Çizgi": "Line", "Ok": "Arrow", "Dikdörtgen": "Rectangle", "Daire / elips": "Circle / ellipse", "Üçgen": "Triangle",
    "Bütününü sil": "Erase whole item", "Değdiğim kısmı sil": "Erase only what I touch", "Silgi boyu": "Eraser size",
    # correction box
    "Doğrusu bu": "This is the right one", "Yaz…": "Type…", "Doğrusunu klavyeyle yaz, Enter'a bas": "Type the right text and press Enter", "Bu yazıyı sil": "Delete this text",
    # settings
    "Menü dili": "Menu language", "Hangi dilde yazıyorsun?": "Which language do you write in?", "Ne yazıyorsun?": "What are you writing?",
    "Her şey": "Everything", "Yalnız harf": "Letters only", "Sayı ve işlem": "Numbers and math", "Yazı biçimi": "Handwriting style",
    "Güzel yazı, ğüşiöç 123": "Neat writing, Abc 123", "Kalem kalınlığı": "Pen thickness", "Dönüştürmeden önce bekleme (saniye)": "Wait before converting (seconds)",
    "Alıştırma: yazımı öğret, doğruluğu ölç": "Practice: teach my writing, measure accuracy",
    "Yanlış okunan yazıya sağ tıkla ve doğrusunu yaz. Program bunu hatırlar.": "Right-click text that was misread and type the right one. The program remembers it.",
    # messages
    "PNG resmi": "PNG picture",
    "Akıllı Kalem zaten açık.": "Smart Pen is already running.", "Program açılamadı:": "The program could not start:",
    # laser, curtain, file, pages, zoom
    "Lazer": "Laser", "Dikkat çekmek için kırmızı nokta. Basılı tutup çizdiğin iz kendiliğinden kaybolur": "A red dot to draw attention. Hold the button and draw: the trace fades by itself",
    "Öğeyi sürükle. Yazıda fare tekerleği boyu değiştirir. Boş yeri sürüklersen sayfa kayar": "Drag an item. On text, the mouse wheel changes its size. Drag an empty place to move the page",
    "Dosya: kaydet, aç, PDF, resim": "File: save, open, PDF, picture", "Perde: ekranı kapat, sürükleyerek yavaş yavaş aç": "Curtain: cover the screen, then drag to reveal it bit by bit",
    "Perdeyi aşağı-yukarı sürükle": "Drag the curtain up or down",
    "Önceki sayfa (Page Up)": "Previous page (Page Up)", "Sonraki sayfa (Page Down)": "Next page (Page Down)", "Sayfalar: yeni sayfa ekle, sayfayı sil": "Pages: add a new page, delete a page",
    "Yeni sayfa ekle": "Add a new page", "Bu sayfayı sil": "Delete this page", "Sayfa değiştir: Page Up / Page Down": "Change page: Page Up / Page Down",
    "Bu sayfa silinsin mi? Bu geri alınamaz.": "Delete this page? This cannot be undone.",
    "Uzaklaş (Ctrl + tekerlek, Ctrl -)": "Zoom out (Ctrl + wheel, Ctrl -)", "Yakınlaş (Ctrl + tekerlek, Ctrl +)": "Zoom in (Ctrl + wheel, Ctrl +)",
    "Gerçek boy, sayfanın başı (Ctrl+0)": "Actual size, top of the page (Ctrl+0)", "%{}": "{}%",
    "Yeni çalışma": "New work", "Aç… (Ctrl+O)": "Open… (Ctrl+O)", "Kaydet (Ctrl+S)": "Save (Ctrl+S)", "Farklı kaydet…": "Save as…", "PDF olarak kaydet…": "Save as PDF…",
    "Akıllı Kalem çalışması": "Smart Pen work", "PDF belgesi": "PDF document", "Dosya açılamadı:": "The file could not be opened:",
    "Çalışma kaydedilmedi. Önce kaydedilsin mi?": "The work has not been saved. Save it first?",
    "Yeni sürüm {} var. İndirmek için tıkla": "Version {} is out. Click to download", "Yeni sürümü denetle (günde bir kez)": "Check for a new version (once a day)",
    "Sürüm": "Version", "Açık": "On", "Kapalı": "Off",
    # practice
    "Alıştırma – Akıllı Kalem": "Practice – Smart Pen",
    "Düz çizgilerin arasına yaz ve bekle. Küçük harfler kesikli çizgiden başlar.": "Write between the solid lines and wait. Small letters start at the dashed line.",
    "Çizimi sil": "Clear drawing", "Bu harfi geç": "Skip this one", "Bitir": "Finish",
    "Neyi çalışacağımı seç…": "Choose what to practise…", "Küçük harfler": "Small letters", "Büyük harfler": "Capital letters", "Rakamlar": "Digits",
    "Matematik sembolleri": "Math symbols", "Karıştırdıklarım": "My mix-ups", "Gruba tıkla ya da karakterleri tek tek seç.": "Click a group or pick characters one by one.",
    "{} karakter seçili": "{} characters selected", "Başla": "Start", "{}. karakter / {}": "character {} of {}", "sembol": "symbol",
    "Şunu yaz:": "Write this:", "rakam": "digit", "büyük harf": "capital letter", "küçük harf": "small letter",
    "Bir tur {} karakter. Şu ana kadar {} örnek öğrenildi. Üç tur yapman önerilir.": "One round has {} characters. {} samples learned so far. Three rounds are recommended.",
    "Bu turda ilk seferde doğru: {} / {}  (%{:.1f})": "Right the first time in this round: {} / {}  ({:.1f}%)",
    "   ·   {}. tur %{:.1f}": "   ·   round {}: {:.1f}%", "Karışanlar: ": "Mixed up: ",
    "Doğru okundu: {}": "Read correctly: {}", "“{}” sandım. Senin {} yazışını öğrendim.": "I thought it was “{}”. I have now learned how you write {}.",
    "Tur bitti: %{:.1f}. Devam edersen program yazına daha çok alışır.": "Round finished: {:.1f}%. Keep going and the program gets better at reading you.",
}


def windows_dili():
    """Turkish on a Turkish Windows, English everywhere else."""
    return TR if ctypes.WinDLL("kernel32").GetUserDefaultUILanguage() & 0x3FF == 0x1F else EN


def dil_sec(d):
    global _secili
    _secili = d if d in DILLER else TR


def c(metin):
    return INGILIZCE[metin] if _secili == EN else metin
