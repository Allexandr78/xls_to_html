import sys
import os
import math
import pandas as pd
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLineEdit, QRadioButton, QTableWidget, QTableWidgetItem, QLabel,
    QFileDialog, QGroupBox, QMessageBox, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtWebEngineWidgets import QWebEngineView


class XLSConverterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("XLS → HTML Converter")
        self.resize(1200, 800)

        self.df_source: pd.DataFrame | None = None
        self.html_result: str = ""
        self.logo_base64 = (
            "iVBORw0KGgoAAAANSUhEUgAAANkAAAAyCAMAAADm444F..."
        )

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()

        # --- файлы ---
        file_layout = QHBoxLayout()
        self.btn_open = QPushButton("Open")
        self.btn_open.clicked.connect(self.open_file)
        self.path_open = QLineEdit()
        self.path_open.setReadOnly(True)

        self.btn_save = QPushButton("Save")
        self.btn_save.clicked.connect(self.save_file)
        self.path_save = QLineEdit()
        self.path_save.setReadOnly(True)

        file_layout.addWidget(self.btn_open)
        file_layout.addWidget(self.path_open, 2)
        file_layout.addWidget(self.btn_save)
        file_layout.addWidget(self.path_save, 2)

        # --- радиокнопки ---
        radio_group = QGroupBox("Výběr kódu (předvolba pro číslo bodu)")
        radio_layout = QHBoxLayout()
        self.radio_first = QRadioButton("První měření (V)")
        self.radio_second = QRadioButton("Druhé měření (ME)")
        self.radio_first.setChecked(True)
        self.radio_first.toggled.connect(self.on_measurement_changed)
        self.radio_second.toggled.connect(self.on_measurement_changed)
        radio_layout.addWidget(self.radio_first)
        radio_layout.addWidget(self.radio_second)
        radio_group.setLayout(radio_layout)

        # --- таблица ---
        self.table_source = QTableWidget()
        self.table_source.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

        # --- html preview ---
        self.html_view = QWebEngineView()
        self.html_view.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )

        main_layout.addLayout(file_layout)
        main_layout.addWidget(radio_group)
        main_layout.addWidget(QLabel("Zdrojový soubor (náhled):"))
        main_layout.addWidget(self.table_source, 2)
        main_layout.addWidget(QLabel("HTML náhled:"))
        main_layout.addWidget(self.html_view, 3)
        self.setLayout(main_layout)

    # ----------------- действия -----------------
    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open XLS/XLSX", "", "Excel Files (*.xls *.xlsx)"
        )
        if not file_path:
            return

        try:
            # читаем без заголовков
            self.df_source = pd.read_excel(file_path, header=None)
        except Exception as e:
            QMessageBox.critical(
                self, "Chyba", f"Nepodařilo se načíst soubor:\n{e}")
            return

        self.path_open.setText(file_path)
        self.fill_table_from_df(self.table_source, self.df_source)
        self.generate_html()
        self.html_view.setHtml(self.html_result)

    def save_file(self):
        if not self.html_result:
            QMessageBox.warning(
                self, "Pozor", "HTML ještě nebyl vygenerován — nejdříve otevřete soubor."
            )
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save HTML", "", "HTML Files (*.html)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(self.html_result)
            self.path_save.setText(file_path)
            QMessageBox.information(
                self, "Uloženo", f"Soubor byl úspěšně uložen:\n{file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Chyba", f"Nepodařilo se uložit soubor:\n{e}")

    def on_measurement_changed(self):
        if self.df_source is not None:
            self.generate_html()
            self.html_view.setHtml(self.html_result)
            self.show_prefixed_preview()

    # ----------------- утилиты -----------------
    def fill_table_from_df(self, table_widget: QTableWidget, df: pd.DataFrame):
        table_widget.clear()
        r, c = df.shape
        table_widget.setRowCount(r)
        table_widget.setColumnCount(c)
        headers = [str(i) for i in range(c)]
        table_widget.setHorizontalHeaderLabels(headers)

        for row in range(r):
            for col in range(c):
                val = df.iat[row, col]
                text = "" if pd.isna(val) else str(val)
                table_widget.setItem(row, col, QTableWidgetItem(text))

    def show_prefixed_preview(self):
        if self.df_source is None:
            return
        df = self.df_source.copy()
        prefix = "V" if self.radio_first.isChecked() else "ME"
        try:
            df.iloc[:, 0] = df.iloc[:, 0].apply(
                lambda x: f"{prefix}{x}" if not pd.isna(x) else ""
            )
        except Exception:
            pass
        self.fill_table_from_df(self.table_source, df)

    @staticmethod
    def is_number_like(x) -> bool:
        try:
            if x is None:
                return False
            if isinstance(x, (int, float)):
                return not (isinstance(x, float) and math.isnan(x))
            float(x)
            return True
        except Exception:
            return False

    def format_number(self, value) -> str:
        if self.is_number_like(value):
            try:
                return f"{float(value):.2f}"
            except Exception:
                return str(value)
        return "" if pd.isna(value) else str(value)

    def format_date(self, value) -> str:
        if pd.isna(value):
            return ""
        if isinstance(value, pd.Timestamp):
            return value.strftime("%d.%m.%Y")
        return str(value)

    def format_time(self, value) -> str:
        if pd.isna(value):
            return ""
        if isinstance(value, pd.Timestamp):
            return value.strftime("%H:%M:%S")
        if hasattr(value, "strftime"):
            return value.strftime("%H:%M:%S")
        s = str(value)
        return s.split(".")[0] if "." in s else s

    # ----------------- генерация HTML -----------------
    def generate_html(self):
        if self.df_source is None:
            self.html_result = ""
            return

        prefix = "V" if self.radio_first.isChecked() else "ME"

        # строки для основной таблицы и для таблицы средних
        rows_html = self.generate_rows(prefix)
        rows_avg_html = self.generate_avg_rows()

        # Читаем шаблон
        BASE_DIR = getattr(sys, '_MEIPASS', os.path.abspath(
            os.path.dirname(__file__)))

        template_path = os.path.join(BASE_DIR, "template.html")

        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()

        # Подстановка данных без .format(), чтобы не сломать CSS
        self.html_result = (
            template
            .replace("{logo_base64}", self.logo_base64)
            .replace("{rows}", rows_html)
            .replace("{rows_avg}", rows_avg_html)
        )

    def generate_rows(self, prefix: str) -> str:
        """Генерация строк основной таблицы (по твоему исходному мэппингу колонок)."""
        if self.df_source is None or self.df_source.empty:
            return ""

        rows_html = []
        for idx in range(self.df_source.shape[0]):
            r = self.df_source.iloc[idx, :]

            def get(i):
                try:
                    return r.iat[i]
                except Exception:
                    return ""

            # A..V по твоему описанию
            a = get(0)
            y = self.format_number(get(1))
            x = self.format_number(get(2))
            h = self.format_number(get(3))
            h_ant = self.format_number(get(4))
            measured = "" if pd.isna(get(5)) else str(get(5))
            date_val = self.format_date(get(6))
            time_val = self.format_time(get(7))
            pdop = self.format_number(get(8))

            # спутники: J(9), K(10), L(11) — ты ранее собирал J и L в "J+L"
            j_ = "" if pd.isna(get(9)) else str(get(9))
            l_ = "" if pd.isna(get(11)) else str(get(11))
            gps_info = f"{j_}+{l_}".strip("+")

            code = "" if pd.isna(get(12)) else str(get(12))
            impulse = "" if pd.isna(get(13)) else str(get(13))
            gps_phase = "" if pd.isna(get(14)) else str(get(14))
            msm_imax = "" if pd.isna(get(15)) else str(get(15))
            kval3d = self.format_number(get(16))
            gdop = self.format_number(get(17))
            s_ = "" if pd.isna(get(18)) else str(get(18))
            u_ = "" if pd.isna(get(20)) else str(get(20))
            gal_bei = "+".join([p for p in (s_, u_) if p])

            hxgn = "" if (self.df_source.shape[1] <= 21 or pd.isna(
                get(21))) else str(get(21))

            point_id = f"{prefix}{a}" if not pd.isna(a) else f"{prefix}"

            rows_html.append(f"""
    <tr>
      <td class="colText">{point_id}</td>
      <td class="colNumber">{y}</td>
      <td class="colNumber">{x}</td>
      <td class="colNumber">{h}</td>
      <td class="colNumber">{h_ant}</td>
      <td class="colText">{measured}</td>
      <td class="colText">{date_val}</td>
      <td class="colText">{time_val}</td>
      <td class="colText">{pdop}</td>
      <td class="colText">{gps_info}</td>
      <td class="colText">{code}</td>
    </tr>
    <tr>
      <td></td><td></td><td></td><td></td>
      <td class="colNumber">{impulse}</td>
      <td style="text-align:left; font-size:9pt;">{gps_phase}</td>
      <td style="text-align:left; font-size:9pt;">{msm_imax}</td>
      <td class="colText">{kval3d}</td>
      <td class="colText">{gdop}</td>
      <td class="colText">{gal_bei}</td>
      <td style="text-align:left; font-size:9pt;">{hxgn}</td>
    </tr>
    <tr><td colspan="20"><hr></td></tr>
""")

        return "".join(rows_html)

    def generate_avg_rows(self) -> str:
        """
        Средние по каждому ID (столбец A=0) для Y(1), X(2), H(3).
        Кód берём как первый непустой из столбца 12 в группе.
        """
        if self.df_source is None or self.df_source.empty:
            return ""

        df = self.df_source.copy()

        # Имя/ID точки — столбец 0
        df["_Bod"] = df.iloc[:, 0]

        # Числовые столбцы для средней
        for col in [1, 2, 3]:
            # безопасно к float
            with pd.option_context("mode.use_inf_as_na", True):
                df[col] = pd.to_numeric(df.iloc[:, col], errors="coerce")

        # первый непустой "Код" по группе (столбец 12, если он есть)
        if df.shape[1] > 12:
            df["_Kod"] = df.iloc[:, 12]
        else:
            df["_Kod"] = pd.NA

        # Агрегация
        grouped = (
            df.groupby("_Bod", dropna=False)
              .agg({
                  1: "mean",
                  2: "mean",
                  3: "mean",
                  "_Kod": lambda s: next((x for x in s if pd.notna(x) and str(x) != ""), "")
              })
            .reset_index()
        )

        rows = []
        for _, row in grouped.iterrows():
            bod = "" if pd.isna(row["_Bod"]) else str(row["_Bod"])
            y = "" if pd.isna(row[1]) else f"{float(row[1]):.2f}"
            x = "" if pd.isna(row[2]) else f"{float(row[2]):.2f}"
            h = "" if pd.isna(row[3]) else f"{float(row[3]):.2f}"
            kod = "" if pd.isna(row["_Kod"]) else str(row["_Kod"])

            rows.append(f"""
    <tr>
      <td class="colText">{bod}</td>
      <td class="colNumber">{y}</td>
      <td class="colNumber">{x}</td>
      <td class="colNumber">{h}</td>
      <td class="colText">{kod}</td>
    </tr>
""")
        return "".join(rows)


# ----------------- запуск -----------------
def main():
    app = QApplication(sys.argv)
    window = XLSConverterApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
