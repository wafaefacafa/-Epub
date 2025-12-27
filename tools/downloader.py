import os
import time
import streamlit as st
from concurrent.futures import ThreadPoolExecutor, as_completed

from ebooklib import epub
from .crawler import WebCrawler
from .config_manager import ConfigManager

SAVE_PATH = os.path.join(os.getcwd(), 'downloads')
PIC_PATH = os.path.join(SAVE_PATH, 'pics')
NOVEL_PATH = os.path.join(SAVE_PATH, 'novels')

crawler = WebCrawler()
config = ConfigManager()


class Downloader:
    def __init__(self):
        if not os.path.exists(SAVE_PATH):
            os.makedirs(SAVE_PATH)
        if not os.path.exists(PIC_PATH):
            os.makedirs(PIC_PATH)
        if not os.path.exists(NOVEL_PATH):
            os.makedirs(NOVEL_PATH)

    def download_pictures(self, urls, volume_name, novel_name, progress_container, cnt=''):
        """下载指定卷的所有图片"""
        volume_path = os.path.join(PIC_PATH, novel_name, volume_name)
        if cnt != '':
            volume_path = os.path.join(PIC_PATH, novel_name, f"{cnt}_{volume_name}")
        if not os.path.exists(volume_path):
            os.makedirs(volume_path)

        with progress_container:
            bar = st.progress(0)
            total = len(urls)
            completed = 0

            def download_one(idx, url):
                suffix = url.split('.')[-1]
                content = crawler.get_image_content(url, use_rate_limit=False)
                if content:
                    file_path = f"{volume_path}/{idx + 1}.{suffix}"
                    with open(file_path, 'wb') as f:
                        f.write(content)
                return idx

            with ThreadPoolExecutor(max_workers=8) as executor:
                futures = [executor.submit(download_one, i, url) for i, url in enumerate(urls)]
                for future in as_completed(futures):
                    completed += 1
                    bar.progress(completed / total, f"⏬ 正在下载 {volume_name} 第{completed}/{total}张图片...")

            bar.progress(1.0, "✅ 下载完成")

    def download_novel(self, book, progress_container, volume_name=None):
        ebook = epub.EpubBook()
        ebook.set_language('zh')
        ebook.add_author(book.basic_info['作者'])
        chapters = []

        def download_chapter_task(item, vol_name):
            name = item['name']
            link = f'{book.base_chapter_url}{item["link"]}'
            
            if name == '插图':
                ch_urls = book.get_chapter_image_urls(vol_name)
                images = []
                if ch_urls:
                    for idx, url in enumerate(ch_urls):
                        suffix = url.split('.')[-1]
                        content = crawler.get_image_content(url, use_rate_limit=False)
                        if content:
                            img_name = f'images/{vol_name}_{idx + 1}.{suffix}'
                            images.append((img_name, content, idx))
                return {'type': 'image', 'name': name, 'content': images}
            else:
                content_soup = crawler.fetch(link, use_rate_limit=False)
                if content_soup:
                    content = content_soup.find('div', id='content')
                    for ul_tag in content.find_all('ul'):
                        ul_tag.decompose()
                    return {'type': 'text', 'name': name, 'content': str(content)}
                return None

        with progress_container:
            if volume_name:
                # 提出指定卷的章节
                volume = book.volumes[volume_name]
                book_name = book.get_formatted_title(config.get('download', 'full_title'))
                ebook.set_title(f"{book_name} {volume_name}")
                bar = st.progress(0)

                results = [None] * len(volume)
                with ThreadPoolExecutor(max_workers=16) as executor:
                    future_to_idx = {executor.submit(download_chapter_task, item, volume_name): i for i, item in enumerate(volume)}
                    completed = 0
                    for future in as_completed(future_to_idx):
                        idx = future_to_idx[future]
                        try:
                            results[idx] = future.result()
                        except Exception as e:
                            print(f"Error downloading chapter: {e}")
                        completed += 1
                        bar.progress(completed / len(volume), f"⏬ 正在下载 {volume_name} 第{completed}/{len(volume)}章节...")

                for res in results:
                    if not res: continue
                    name = res['name']
                    chapter = epub.EpubHtml(title=name, file_name=f'{name}.xhtml', lang='zh')

                    if res['type'] == 'image':
                        chapter.content = ''
                        for img_name, content, idx in res['content']:
                            ebook.add_item(
                                epub.EpubItem(file_name=img_name, media_type='image/jpeg', content=content))
                            chapter.content += f'<img src="{img_name}">'

                            # 封面的图片位置
                            if idx == config.get('download', 'default_cover_index'):
                                # 设置分卷封面
                                suffix = img_name.split('.')[-1]
                                ebook.set_cover(f'{volume_name}/cover.{suffix}', content)
                    else:
                        chapter.content = f'<html><h2>{name}</h2><body>{res["content"]}</body></html>'

                    ebook.add_item(chapter)
                    chapters.append(chapter)
                    ebook.toc.append(epub.Link(f'{name}.xhtml', name, name))

                ebook.spine = ['nav'] + chapters
                ebook.add_item(epub.EpubNav())
                path = os.path.join(NOVEL_PATH, book_name, f'{volume_name}.epub')
                if not os.path.exists(os.path.join(NOVEL_PATH, book_name)):
                    os.makedirs(os.path.join(NOVEL_PATH, book_name))
                epub.write_epub(path, ebook, {})
                bar.progress(1.0, f"✅ {book_name} {volume_name} 下载完成")
                st.success(f"小说 {book_name} {volume_name} 下载完成")

            else:
                with st.spinner(f"正在下载封面..."):
                    # 下载整本小说
                    ebook.set_title(book.get_formatted_title(config.get('download', 'full_title')))

                    # 获取小说封面
                    cover_name = book.basic_info['cover'].split('/')[-1]
                    cover_content = book.get_cover_content()
                    if cover_content:
                        ebook.set_cover(cover_name, cover_content)

                # 1. 收集所有需要下载的任务
                all_tasks = []
                for volume_name, volume in book.volumes.items():
                    for item in volume:
                        all_tasks.append({
                            'volume_name': volume_name,
                            'item': item
                        })
                
                total_tasks = len(all_tasks)
                main_bar = st.progress(0, text=f"正在并发下载所有章节 (0/{total_tasks})...")
                
                # 2. 并发下载所有章节
                downloaded_results = {} # key: (volume_name, chapter_name), value: result
                
                with ThreadPoolExecutor(max_workers=32) as executor:
                    future_to_task = {
                        executor.submit(download_chapter_task, task['item'], task['volume_name']): task 
                        for task in all_tasks
                    }
                    
                    completed = 0
                    for future in as_completed(future_to_task):
                        task = future_to_task[future]
                        try:
                            res = future.result()
                            # 使用 (卷名, 章节名) 作为唯一标识，或者直接用 task 索引
                            # 这里简单起见，我们假设章节名在卷内唯一，或者我们直接按顺序处理
                            # 为了保证顺序，我们其实应该按 index 存储，但这里是乱序完成的
                            # 所以我们需要一个 key。
                            # 更好的方法是直接把 result 存回 task 对象或者一个大字典
                            downloaded_results[(task['volume_name'], task['item']['name'])] = res
                        except Exception as e:
                            print(f"Error downloading {task['item']['name']}: {e}")
                        
                        completed += 1
                        main_bar.progress(completed / total_tasks, f"正在并发下载所有章节 ({completed}/{total_tasks})...")

                main_bar.progress(1.0, "✅ 下载完成，正在生成 EPUB...")

                # 3. 按顺序组装 EPUB
                for volume_name, volume in book.volumes.items():
                    chapter = epub.EpubHtml(title=volume_name, file_name=f'{volume_name}.xhtml', lang='zh')
                    text = f'<img src=images/{volume_name}_1.jpg>'
                    
                    for item in volume:
                        res = downloaded_results.get((volume_name, item['name']))
                        if not res: continue
                        
                        if res['type'] == 'image':
                            for img_name, content, idx in res['content']:
                                ebook.add_item(
                                    epub.EpubItem(file_name=img_name, media_type='image/jpeg', content=content))
                                text += f'<img src="{img_name}">'
                            text += '<br>'
                        else:
                            text += f'<h2>{res["name"]}</h2><body>{res["content"]}</body><br>'
                            
                    chapter.content = f'<html>{text}</html>'
                    ebook.add_item(chapter)
                    chapters.append(chapter)
                    ebook.toc.append(epub.Link(f'{volume_name}.xhtml', volume_name, volume_name))

                ebook.spine = ['nav'] + chapters
                ebook.add_item(epub.EpubNav())
                path = os.path.join(NOVEL_PATH, f'{book.basic_info["标题"]}.epub')
                epub.write_epub(path, ebook, {})
                main_bar.empty()
