import tkinter
from dataclasses import dataclass, field
from datetime import date as Date
from datetime import datetime
from pathlib import Path
from tkinter import ttk
from typing import Literal

PAST_MAX = 7
FUTURE_MAX = 14
HEADERS = ("Date", "Years", "Name", "Description")
HEADERS = ("Datum", "Jahre", "Name", "Beschreibung")
FILEPATH = Path("feierliste.csv")
DATE_FORMAT = "%d.%m.%Y"

today: Date = None  # type: ignore


@dataclass(order=True)
class Celebration:
    delta: int = field(init=False)
    date: Date
    family_name: str
    given_name: str
    desc: str

    @property
    def name(self) -> str:
        if self.family_name and self.given_name:
            return f"{self.family_name}, {self.given_name}"
        else:
            return self.family_name if self.family_name else self.given_name

    def _date_with_year(self, year: int, d: Literal["past", "future"]) -> Date:
        try:
            return self.date.replace(year)
        except ValueError:
            match d:
                case "past":
                    return self.date.replace(year, 3, 1)
                case "future":
                    return self.date.replace(year, 2, 28)

    def __post_init__(self) -> None:
        past = min(
            d
            for y in (today.year, today.year - 1)
            if (d := (today - self._date_with_year(y, "past")).days) >= 0
        )
        future = min(
            d
            for y in (today.year, today.year + 1)
            if (d := (self._date_with_year(y, "future") - today).days) >= 0
        )
        self.delta = past if past < future else -future
        # print(date, past, -future, delta)
        assert -183 <= self.delta <= 183


def read_file() -> list[Celebration]:
    cel: list[Celebration] = []

    with FILEPATH.open("r") as f:
        for line in f:
            p = [s.strip() for s in line.split(";")]
            if len(p) != 4:
                print("Fehler in Zeile:", line)
                raise ValueError("Fehlerhafte Zeile in feierliste.txt")
            family_name, given_name, date, desc = p
            date = datetime.strptime(date, DATE_FORMAT).date()

            cel.append(Celebration(date, family_name, given_name, desc))

    cel.sort(reverse=False)
    return cel


def display(tv: ttk.Treeview, cel: list[Celebration]) -> None:
    tv.delete(*tv.get_children())

    for c in cel:
        if -FUTURE_MAX <= c.delta < PAST_MAX:
            row = tv.insert(
                "",
                "end",
                values=(
                    c.date.strftime(DATE_FORMAT),
                    today.year - c.date.year if c.date.year > 1900 else "?",
                    "   " + c.name,
                    c.desc,
                ),
            )
            if c.delta > 0:
                tag = "past"
            elif c.delta == 0:
                tag = "today"
            elif c.delta > -3:
                tag = "close_future"
            else:
                tag = "future"
            tv.item(row, tags=tag)


def main() -> None:
    root = tkinter.Tk()
    root.geometry("950x600")

    tv = ttk.Treeview(root, columns=(0, 1, 2, 3), show="headings", selectmode="none")
    tv.pack(fill="both", side="left", expand=True)
    for i, text in enumerate(HEADERS):
        tv.heading(i, text=text)
    tv.column(0, anchor="center", width=140, stretch=False)
    tv.column(1, anchor="e", width=70, stretch=False)
    tv.column(2, anchor="w", width=360)
    tv.column(3, anchor="w", width=330)

    tv.tag_configure("past", foreground="#44f")
    tv.tag_configure("today", foreground="#f00")
    tv.tag_configure("close_future", foreground="#b70")
    tv.tag_configure("future", foreground="#090")

    style = ttk.Style()
    style.configure("Treeview", font=("TkDefaultFont", 16))
    style.configure("Treeview.Heading", font=("TkDefaultFont", 16, "bold"))
    style.configure("Treeview", rowheight=32)

    scrollbar = ttk.Scrollbar(root, orient="vertical", command=tv.yview)
    scrollbar.pack(side="right", fill="y")
    tv.configure(yscrollcommand=scrollbar.set)

    def update(set_new_timer: bool = False) -> None:
        # print("update called")

        global today
        today = Date.today()
        # today = Date(2025, 3, 1)

        root.title("Feierliste - " + today.strftime(DATE_FORMAT))

        cel = read_file()
        display(tv, cel)
        now = datetime.now()
        seconds_until_midnight = 24 * 3_600 - 60 * (60 * now.hour + now.minute) - now.second
        if set_new_timer:
            # print("setting new timer for", seconds_until_midnight, "seconds")
            root.after(1_000 * (60 + seconds_until_midnight), update, True)

    root.bind("<Button>", lambda event: update())

    update(True)
    root.mainloop()


if __name__ == "__main__":
    main()
