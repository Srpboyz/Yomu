from copy import copy
from datetime import datetime
from typing import TYPE_CHECKING

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QVBoxLayout, QLabel

from yomu.core.models import Manga, MangaHistory
from .components.cardlist import CardItem, CardList
from .components.thumbnail import ThumbnailWidget
from .stack import StackWidgetMixin

if TYPE_CHECKING:
    from .window import ReaderWindow


class HistoryItem(CardItem):
    def __init__(self, parent: History, history: MangaHistory) -> None:
        super().__init__(parent, history.manga.title)
        self.manga = history.manga

        self.time_widget = QLabel(self)
        self.time_widget.setObjectName("Time")
        self.time_widget.setText(f"Last read on {history.opened:%B %d, %Y}")
        self.name_widget.setObjectName("Title")

        layout = QVBoxLayout()
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.name_widget)
        layout.addWidget(self.time_widget)

        self.thumbnail_widget = ThumbnailWidget(self)
        self.thumbnail_widget.setFixedSize(75, 52)
        self.thumbnail_widget.fetch_thumbnail()
        self.layout().insertWidget(0, self.thumbnail_widget)
        self.layout().addLayout(layout)

    def update_manga(self, manga: Manga) -> None:
        old = self.manga
        if old.title != manga.title:
            self.name_widget.setText(manga.title)
        if old.thumbnail != manga.thumbnail:
            self.thumbnail_widget.fetch_thumbnail()
        self.manga = manga

    def update_timestamp(self) -> None:
        self.time_widget.setText(f"Last read on {datetime.now():%B %d, %Y}")


class History(CardList[HistoryItem], StackWidgetMixin):
    def __init__(self, window: ReaderWindow) -> None:
        super().__init__(window)
        self.layout().setDirection(QVBoxLayout.Direction.BottomToTop)

        app = window.app
        for manga_history in reversed(app.sql.get_history()):
            self.add_card(HistoryItem(self, manga_history))
        app.history_updated.connect(self.on_history_updated)
        app.manga_details_updated.connect(self.on_manga_updated)
        app.manga_thumbnail_changed.connect(self.on_manga_updated)

    def eventFilter(self, a0: QObject | None, a1: QEvent | None) -> bool:
        if (
            isinstance(a0, HistoryItem)
            and a1.type() == QEvent.Type.MouseButtonRelease
            and a1.button() == Qt.MouseButton.LeftButton
        ):
            self.window().mangacard.manga = a0.manga
        return super().eventFilter(a0, a1)

    def on_manga_updated(self, manga: Manga) -> None:
        for item in self:
            if item.manga == manga:
                item.update_manga(copy(manga))
                break

    def on_history_updated(self, manga: Manga) -> None:
        layout = self.layout()
        for item in layout:
            if item.manga == manga:
                item.update_timestamp()
                layout.removeWidget(item)
                layout.addWidget(item)
                break
        else:
            if layout.count() == 50:
                layout.widgetAt(0).deleteLater()
            layout.addWidget(
                HistoryItem(self, MangaHistory(manga=manga, opened=datetime.now()))
            )

    def set_current_widget(self) -> None:
        super().set_current_widget()
        window = self.window()
        window.titlebar.refresh_button.hide()
        window.setWindowTitle("History")

    def clear_widget(self) -> None:
        super().clear_widget()
        self.window().titlebar.refresh_button.show()
