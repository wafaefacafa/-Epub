import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import os
import base64
import mimetypes
from urllib.parse import unquote

class EpubReader:
    def __init__(self, file_path):
        self.file_path = file_path
        self.book = None
        self.chapters = []
        self._load_book()

    def _load_book(self):
        """加载 EPUB 文件"""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"EPUB file not found: {self.file_path}")
        try:
            self.book = epub.read_epub(self.file_path)
            self._parse_chapters()
        except Exception as e:
            print(f"Error loading epub: {e}")
            self.chapters = []

    def _parse_chapters(self):
        """解析章节列表"""
        self.chapters = []
        # 遍历 spine 获取阅读顺序
        for item in self.book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                self.chapters.append({
                    'id': item.get_id(),
                    'title': item.get_name(), # 这里的 name 可能是文件名，需要进一步提取标题
                    'content': item.get_content(),
                    'item': item
                })
        
        # 尝试从 toc (Table of Contents) 获取更准确的标题
        # 这是一个简化的处理，实际 EPUB 结构可能很复杂
        # 这里我们主要依赖 spine 的顺序，但尝试匹配 toc 的标题
        toc_map = {}
        for item in self.book.toc:
            if isinstance(item, tuple): # (section, [list of items])
                section = item[0]
                if hasattr(section, 'href'):
                    toc_map[section.href] = section.title
            elif hasattr(item, 'href'):
                toc_map[item.href] = item.title
        
        for chapter in self.chapters:
            file_name = chapter['item'].file_name
            if file_name in toc_map:
                chapter['title'] = toc_map[file_name]
            else:
                # 尝试从内容中提取 h1/h2
                soup = BeautifulSoup(chapter['content'], 'lxml')
                h1 = soup.find('h1')
                if h1:
                    chapter['title'] = h1.get_text()
                else:
                    # 如果没有标题，使用文件名作为备选
                    chapter['title'] = file_name

    def get_chapter_count(self):
        return len(self.chapters)

    def get_chapter_title(self, index):
        if 0 <= index < len(self.chapters):
            return self.chapters[index]['title']
        return "Unknown Chapter"

    def get_chapter_content(self, index):
        """获取章节文本内容（HTML），并将图片转换为 base64"""
        if 0 <= index < len(self.chapters):
            content = self.chapters[index]['content']
            soup = BeautifulSoup(content, 'lxml')
            
            # 辅助函数：处理单个图片标签
            def process_image_tag(tag, attr_name):
                src = tag.get(attr_name)
                if not src: return
                
                # 解码 URL
                src = unquote(src)
                image_item = None
                
                # 1. 尝试直接通过 href 查找
                possible_paths = [
                    src,
                    src.replace('../', ''),
                    os.path.basename(src),
                    f"images/{os.path.basename(src)}",
                    f"OEBPS/images/{os.path.basename(src)}"
                ]
                
                for path in possible_paths:
                    try:
                        item = self.book.get_item_with_href(path)
                        if item:
                            image_item = item
                            break
                    except:
                        continue
                        
                # 2. 遍历所有图片项进行文件名匹配
                if not image_item:
                    target_filename = os.path.basename(src)
                    for item in self.book.get_items_of_type(ebooklib.ITEM_IMAGE):
                        if os.path.basename(item.file_name) == target_filename:
                            image_item = item
                            break
                
                if image_item:
                    try:
                        image_content = image_item.get_content()
                        # 扩展 MIME 类型支持
                        ext = os.path.splitext(image_item.file_name)[1].lower()
                        mime_map = {
                            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
                            '.png': 'image/png', '.gif': 'image/gif',
                            '.svg': 'image/svg+xml', '.webp': 'image/webp',
                            '.bmp': 'image/bmp'
                        }
                        mime_type = mime_map.get(ext) or mimetypes.guess_type(image_item.file_name)[0] or 'application/octet-stream'
                        
                        b64_data = base64.b64encode(image_content).decode('utf-8')
                        tag[attr_name] = f"data:{mime_type};base64,{b64_data}"
                        
                        # 样式处理
                        if tag.name == 'img':
                            tag['style'] = "max_width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin: 10px 0;"
                    except Exception as e:
                        print(f"Error processing image {src}: {e}")

            # 处理 <img> 标签
            for img in soup.find_all('img'):
                process_image_tag(img, 'src')
                
            # 处理 <image> 标签 (SVG)
            for img in soup.find_all('image'):
                if img.get('xlink:href'):
                    process_image_tag(img, 'xlink:href')
                elif img.get('href'):
                    process_image_tag(img, 'href')

            body = soup.find('body')
            if body:
                return "".join([str(c) for c in body.contents])
            return str(soup)
        return "End of Book"

    def get_chapter_text(self, index):
        """获取纯文本内容"""
        html = self.get_chapter_content(index)
        soup = BeautifulSoup(html, 'lxml')
        return soup.get_text(separator='\n\n')
