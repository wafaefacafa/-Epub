import json
import os
import time
from typing import List, Dict, Optional

LIBRARY_FILE = os.path.join(os.getcwd(), 'config', 'library.json')

class LibraryManager:
    def __init__(self):
        self.library_file = LIBRARY_FILE
        self.books = self._load_library()

    def _load_library(self) -> List[Dict]:
        """加载书架数据"""
        if not os.path.exists(self.library_file):
            return []
        try:
            with open(self.library_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save_library(self):
        """保存书架数据"""
        os.makedirs(os.path.dirname(self.library_file), exist_ok=True)
        with open(self.library_file, 'w', encoding='utf-8') as f:
            json.dump(self.books, f, ensure_ascii=False, indent=4)

    def add_book(self, book_info: Dict):
        """
        添加书籍到书架
        book_info: {
            'book_id': str,
            'title': str,
            'author': str,
            'cover_url': str,
            'file_path': str, # epub 文件路径
            'cover_path': str, # 本地封面路径
            'last_read_chapter': int, # 章节索引
            'last_read_time': float
        }
        """
        # 检查是否已存在，如果存在则更新
        for i, book in enumerate(self.books):
            if book['book_id'] == book_info['book_id']:
                # 保留原有的阅读进度
                book_info['last_read_chapter'] = book.get('last_read_chapter', 0)
                book_info['last_read_time'] = time.time()
                self.books[i].update(book_info)
                self._save_library()
                return

        # 新书
        book_info['last_read_chapter'] = 0
        book_info['last_read_time'] = time.time()
        self.books.append(book_info)
        self._save_library()

    def get_book(self, book_id: str) -> Optional[Dict]:
        """获取书籍信息"""
        for book in self.books:
            if str(book['book_id']) == str(book_id):
                return book
        return None

    def get_all_books(self) -> List[Dict]:
        """获取所有书籍，按最后阅读时间排序"""
        return sorted(self.books, key=lambda x: x.get('last_read_time', 0), reverse=True)

    def update_progress(self, book_id: str, chapter_index: int):
        """更新阅读进度"""
        for book in self.books:
            if str(book['book_id']) == str(book_id):
                book['last_read_chapter'] = chapter_index
                book['last_read_time'] = time.time()
                self._save_library()
                break

    def remove_book(self, book_id: str):
        """从书架移除书籍（不删除文件）"""
        self.books = [b for b in self.books if str(b['book_id']) != str(book_id)]
        self._save_library()
