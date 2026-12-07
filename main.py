import threading
import os
from pathlib import Path
import customtkinter as ctk
from tkinter import filedialog, messagebox
import pymupdf  # PyMuPDF

# Налаштування теми (системна тема, синій акцент)
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class PDFExtractorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Витягування фото з архівних PDF")
        self.geometry("540x320")
        self.resizable(False, False)

        self.pdf_path = None
        self.output_folder = None

        # Заголовок
        self.label_title = ctk.CTkLabel(
            self, 
            text="Витягування зображень з PDF", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.label_title.pack(pady=(20, 5))

        self.label_sub = ctk.CTkLabel(
            self, 
            text="Оберіть архівний PDF-файл, щоб зберегти всі фотографії окремо",
            text_color="gray"
        )
        self.label_sub.pack(pady=(0, 20))

        # Блок вибору файлу
        self.file_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.file_frame.pack(fill="x", padx=30)

        self.entry_path = ctk.CTkEntry(
            self.file_frame, 
            placeholder_text="Файл не обрано...", 
            state="readonly",
            height=38
        )
        self.entry_path.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_browse = ctk.CTkButton(
            self.file_frame, 
            text="Обрати PDF", 
            width=120,
            height=38,
            command=self.select_file
        )
        self.btn_browse.pack(side="right")

        # Кнопка старту
        self.btn_start = ctk.CTkButton(
            self, 
            text="Витягнути фото", 
            font=ctk.CTkFont(size=15, weight="bold"),
            height=42,
            state="disabled",
            command=self.start_extraction_thread
        )
        self.btn_start.pack(pady=25)

        # Шкала прогресу та статус
        self.progressbar = ctk.CTkProgressBar(self, width=480)
        self.progressbar.set(0)
        self.progressbar.pack(pady=(0, 10))

        self.label_status = ctk.CTkLabel(self, text="Очікування вибору файлу...")
        self.label_status.pack()

    def select_file(self):
        file_selected = filedialog.askopenfilename(
            title="Оберіть архівний PDF-файл",
            filetypes=[("PDF файли", "*.pdf")]
        )
        if file_selected:
            self.pdf_path = Path(file_selected)
            
            # Оновлюємо текстове поле
            self.entry_path.configure(state="normal")
            self.entry_path.delete(0, "end")
            self.entry_path.insert(0, str(self.pdf_path))
            self.entry_path.configure(state="readonly")
            
            self.btn_start.configure(state="normal")
            self.progressbar.set(0)
            self.label_status.configure(text="Готово до роботи. Натисніть «Витягнути фото».")

    def start_extraction_thread(self):
        # Блокуємо кнопки під час роботи
        self.btn_browse.configure(state="disabled")
        self.btn_start.configure(state="disabled")
        self.progressbar.set(0)
        
        # Запускаємо у фоновому потоці, щоб вікно не зависало
        thread = threading.Thread(target=self.extract_images, daemon=True)
        thread.start()

    def extract_images(self):
        try:
            # Створюємо папку поруч із самим PDF-файлом
            self.output_folder = self.pdf_path.parent / f"{self.pdf_path.stem}_фото"
            self.output_folder.mkdir(parents=True, exist_ok=True)

            doc = pymupdf.open(self.pdf_path)
            total_pages = len(doc)
            count = 0

            for page_num in range(total_pages):
                # Оновлюємо прогрес у вікні
                progress = (page_num + 1) / total_pages
                self.after(0, self.update_progress, progress, page_num + 1, total_pages)

                page = doc[page_num]
                images = page.get_images(full=True)

                for img_index, img in enumerate(images, start=1):
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]

                    # Ігноруємо дрібні іконки (менше 50 КБ)
                    if len(image_bytes) < 50 * 1024:
                        continue

                    count += 1
                    filename = f"page_{page_num + 1:04d}_img_{img_index}.{image_ext}"
                    filepath = self.output_folder / filename

                    with open(filepath, "wb") as f:
                        f.write(image_bytes)

            doc.close()
            self.after(0, self.on_complete, count)

        except Exception as e:
            self.after(0, self.on_error, str(e))

    def update_progress(self, progress, current_page, total_pages):
        self.progressbar.set(progress)
        self.label_status.configure(text=f"Обробка сторінки {current_page} з {total_pages}...")

    def on_complete(self, count):
        self.btn_browse.configure(state="normal")
        self.btn_start.configure(state="normal")
        self.label_status.configure(text=f"Готово! Витягнуто {count} фото.")
        
        if messagebox.askyesno("Успіх!", f"Витягнуто {count} фото у папку:\n{self.output_folder}\n\nВідкрити цю папку зараз?"):
            os.startfile(self.output_folder)

    def on_error(self, error_msg):
        self.btn_browse.configure(state="normal")
        self.btn_start.configure(state="normal")
        self.label_status.configure(text="Виникла помилка під час обробки.")
        messagebox.showerror("Помилка", f"Не вдалося обробити файл:\n{error_msg}")


if __name__ == "__main__":
    app = PDFExtractorApp()
    app.mainloop()
