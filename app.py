import os
import time
import streamlit as st
from tools.book import Book
from tools.config_manager import ConfigManager
from tools.crawler import WebCrawler
from tools.downloader import Downloader
from tools.library_manager import LibraryManager
from tools.epub_reader import EpubReader

# 初始化工具
config = ConfigManager()
crawler = WebCrawler()
downloader = Downloader()
library = LibraryManager()

# 设置页面配置
st.set_page_config(
    page_title="Wenku8 Reader",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 页面函数定义 ---

def local_css():
    st.markdown("""
    <style>
    /* 侧边栏样式优化 */
    section[data-testid="stSidebar"] {
        background-color: #f8f9fa;
        border-right: 1px solid #e9ecef;
    }
    
    /* 书籍卡片高级样式 */
    .book-card {
        background-color: white;
        border-radius: 12px;
        padding: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        transition: transform 0.2s, box-shadow 0.2s;
        border: 1px solid #f0f0f0;
        height: 100%;
    }
    .book-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 15px rgba(0,0,0,0.1);
    }
    
    /* 按钮美化 */
    .stButton button {
        border-radius: 8px;
        font-weight: 500;
    }
    
    /* 进度条容器 */
    .download-progress {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #e9ecef;
        margin-top: 10px;
    }
    
    /* 隐藏默认菜单 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

def home_page():
    st.markdown("""
    <div style="text-align: center; padding: 40px 0;">
        <h1>👋 欢迎使用 Wenku8 Reader</h1>
        <p style="font-size: 1.2em; color: #666;">您的个人轻小说图书馆，沉浸式阅读体验。</p>
    </div>
    """, unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns(3)
    
    with c1:
        with st.container(border=True):
            st.markdown("### 📚 本地书架")
            st.markdown("管理您的私人藏书，自动记录阅读进度，随时随地继续阅读。")
            if st.button("前往书架", use_container_width=True):
                st.session_state.page = "bookshelf"
                st.rerun()
                
    with c2:
        with st.container(border=True):
            st.markdown("### 🛒 在线书城")
            st.markdown("直接连接轻小说文库，支持按书名、作者搜索，一键下载 EPUB。")
            if st.button("前往书城", use_container_width=True):
                st.session_state.page = "store"
                st.rerun()
                
    with c3:
        with st.container(border=True):
            st.markdown("### 📖 沉浸阅读")
            st.markdown("支持多种主题配色、字体调节，完美还原插图，提供最佳阅读体验。")
            st.markdown("*在书架选择书籍开始阅读*")

    st.divider()
    st.markdown("### ✨ 功能亮点")
    
    col1, col2 = st.columns(2)
    with col1:
        st.info("**全格式支持**\n\n支持 JPG, PNG, GIF, WEBP, BMP 及 SVG 矢量插图，完美还原小说原貌。")
    with col2:
        st.success("**极速下载**\n\n多线程并发下载技术，大幅提升章节与插图的下载速度。")

def bookshelf_page():
    # 顶部导航区域
    c1, c2 = st.columns([6, 1])
    with c1:
        st.markdown("## 📚 我的藏书")
        st.caption("在这里管理和阅读您下载的小说")
    with c2:
        if st.button("🏠 返回首页", key="back_home_shelf", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
            
    st.divider()
    
    books = library.get_all_books()
    
    if not books:
        st.container().info("👋 欢迎！书架目前是空的，请前往「书城」下载您喜欢的小说。")
        return

    # 使用更精致的网格布局
    cols = st.columns(4)
    for i, book in enumerate(reversed(books)):
        with cols[i % 4]:
            # 模拟卡片容器
            with st.container(border=True):
                # 封面区域
                cover_path = book.get('cover_path')
                if cover_path and os.path.exists(cover_path):
                    st.image(cover_path, use_container_width=True)
                else:
                    st.image("https://via.placeholder.com/150x200?text=No+Cover", use_container_width=True)
                
                # 信息区域
                st.markdown(f"**{book['title']}**")
                st.caption(f"👤 {book['author']}")
                
                # 进度显示
                last_read = book.get('last_read_chapter', 0)
                st.progress(0, text=f"进度: 第 {last_read + 1} 章")
                
                # 操作按钮
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("📖 阅读", key=f"read_{book['book_id']}", use_container_width=True, type="primary"):
                        st.session_state.current_book_id = book['book_id']
                        st.session_state.page = "reader"
                        st.rerun()
                with c2:
                    if st.button("🗑️", key=f"del_{book['book_id']}", help="删除书籍", use_container_width=True):
                        library.remove_book(book['book_id'])
                        st.rerun()

def reader_page():
    if 'current_book_id' not in st.session_state:
        st.session_state.page = "bookshelf"
        st.rerun()
        return

    book_info = library.get_book(st.session_state.current_book_id)
    if not book_info:
        st.error("书籍不存在")
        time.sleep(1)
        st.session_state.page = "bookshelf"
        st.rerun()
        return

    file_path = book_info.get('file_path')
    
    # 初始化阅读器
    if 'reader' not in st.session_state or st.session_state.get('reader_book_id') != book_info['book_id']:
        with st.spinner("📖 正在打开书籍..."):
            try:
                st.session_state.reader = EpubReader(file_path)
                st.session_state.reader_book_id = book_info['book_id']
                st.session_state.current_chapter_index = book_info.get('last_read_chapter', 0)
            except Exception as e:
                st.error(f"无法打开书籍: {e}")
                return

    reader = st.session_state.reader
    total_chapters = reader.get_chapter_count()
    current_index = st.session_state.current_chapter_index

    # --- 阅读器侧边栏控制 ---
    with st.sidebar:
        # 顶部返回导航
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🏠 首页", use_container_width=True):
                st.session_state.page = "home"
                st.rerun()
        with c2:
            if st.button("📚 书架", use_container_width=True):
                st.session_state.page = "bookshelf"
                st.rerun()
        
        st.divider()
        st.markdown("### 📖 阅读控制")
        
        # 目录跳转
        st.markdown("#### 目录")
        chapter_titles = [reader.get_chapter_title(i) for i in range(total_chapters)]
        new_index = st.selectbox(
            "选择章节", 
            options=range(total_chapters), 
            format_func=lambda i: f"{i+1}. {chapter_titles[i]}",
            index=current_index,
            label_visibility="collapsed"
        )
        
        if new_index != current_index:
            st.session_state.current_chapter_index = new_index
            library.update_progress(book_info['book_id'], new_index)
            st.rerun()
            
        st.divider()
        
        # 样式设置
        with st.expander("🎨 样式设置", expanded=True):
            font_size = st.slider("字体大小", 14, 36, 20)
            line_height = st.slider("行高", 1.2, 2.5, 1.8)
            theme = st.select_slider("主题配色", options=["Light", "Sepia", "Dark", "Night"])
            
        st.divider()
        if st.button("🔙 退出阅读", use_container_width=True):
            st.session_state.page = "bookshelf"
            st.rerun()

    # --- 主阅读区域 ---
    
    # 主题映射
    themes = {
        "Light": {"bg": "#ffffff", "text": "#2c3e50", "border": "#e0e0e0"},
        "Sepia": {"bg": "#f4ecd8", "text": "#5b4636", "border": "#dccfb8"},
        "Dark": {"bg": "#2d2d2d", "text": "#e0e0e0", "border": "#404040"},
        "Night": {"bg": "#000000", "text": "#a0a0a0", "border": "#333333"}
    }
    current_theme = themes[theme]

    # 标题
    st.markdown(f"<h2 style='text-align: center; color: {current_theme['text']}; margin-bottom: 30px;'>{reader.get_chapter_title(current_index)}</h2>", unsafe_allow_html=True)
    
    # 内容容器
    content = reader.get_chapter_content(current_index)
    html_content = f"""
    <div style="
        background-color: {current_theme['bg']};
        color: {current_theme['text']};
        font-size: {font_size}px;
        line-height: {line_height};
        font-family: 'Georgia', 'Times New Roman', serif;
        padding: 40px;
        border-radius: 8px;
        border: 1px solid {current_theme['border']};
        max_width: 900px;
        margin: 0 auto;
    ">
        {content}
    </div>
    """
    st.markdown(html_content, unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # 底部翻页栏
    c1, c2, c3 = st.columns([1, 2, 1])
    with c1:
        if current_index > 0:
            if st.button("⬅️ 上一章", use_container_width=True):
                st.session_state.current_chapter_index -= 1
                library.update_progress(book_info['book_id'], st.session_state.current_chapter_index)
                st.rerun()
    with c3:
        if current_index < total_chapters - 1:
            if st.button("下一章 ➡️", use_container_width=True, type="primary"):
                st.session_state.current_chapter_index += 1
                library.update_progress(book_info['book_id'], st.session_state.current_chapter_index)
                st.rerun()

def store_page():
    # 顶部导航区域
    c1, c2 = st.columns([6, 1])
    with c1:
        st.markdown("## 🛒 书城 & 下载")
        st.caption("搜索并下载轻小说文库的资源")
    with c2:
        if st.button("🏠 返回首页", key="back_home_store", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
            
    # 搜索区域
    with st.container(border=True):
        c1, c2 = st.columns([1, 4])
        with c1:
            search_type = st.selectbox("搜索方式", ["按编号", "按书名", "按作者"])
        with c2:
            # 动态设置 placeholder
            placeholders = {
                "按编号": "请输入小说编号 (例如: 2888)",
                "按书名": "请输入小说名称 (例如: 刀剑神域)",
                "按作者": "请输入作者名称 (例如: 川原砾)"
            }
            current_placeholder = placeholders.get(search_type, "请输入搜索内容")
            
            c2_1, c2_2 = st.columns([4, 1])
            with c2_1:
                search_query = st.text_input("搜索关键词", placeholder=current_placeholder, label_visibility="collapsed")
            with c2_2:
                search_btn = st.button("🔍 搜索", type="primary", use_container_width=True)

    if search_btn:
        if not search_query:
            st.warning("请输入搜索内容")
        else:
            # 清除旧的搜索状态
            if 'search_result' in st.session_state:
                del st.session_state.search_result
            if 'search_results_list' in st.session_state:
                del st.session_state.search_results_list
                
            with st.spinner("正在连接文库搜索..."):
                try:
                    if search_type == "按编号":
                        if not search_query.isdigit():
                            st.error("编号必须为数字")
                        else:
                            book = Book(search_query)
                            if book.basic_info:
                                st.session_state.search_result = book
                            else:
                                st.error("未找到该编号的小说")
                    else:
                        # 按书名或作者搜索
                        search_key_type = 'articlename' if search_type == "按书名" else 'author'
                        results = crawler.search(search_query, search_key_type)
                        
                        if results:
                            st.session_state.search_results_list = results
                            # 如果只有一个结果，直接显示详情
                            if len(results) == 1:
                                book = Book(results[0]['id'])
                                if book.basic_info:
                                    st.session_state.search_result = book
                        else:
                            st.warning("未找到相关书籍，请尝试更换关键词")
                            
                except Exception as e:
                    st.error(f"搜索出错: {e}")

    # 1. 展示搜索结果列表 (当没有选中具体书籍时)
    if 'search_results_list' in st.session_state and 'search_result' not in st.session_state:
        st.divider()
        st.markdown(f"### 搜索结果 ({len(st.session_state.search_results_list)})")
        
        results = st.session_state.search_results_list
        cols = st.columns(4)
        for i, res in enumerate(results):
            with cols[i % 4]:
                with st.container(border=True):
                    try:
                        st.image(res['cover'], use_container_width=True)
                    except:
                        st.image("https://via.placeholder.com/150x200?text=No+Cover", use_container_width=True)
                    
                    st.markdown(f"**{res['title']}**")
                    
                    if st.button("查看详情", key=f"view_{res['id']}", use_container_width=True):
                        with st.spinner("正在获取书籍详情..."):
                            book = Book(res['id'])
                            if book.basic_info:
                                st.session_state.search_result = book
                                st.rerun()

    # 2. 展示书籍详情 (当选中了具体书籍时)
    if 'search_result' in st.session_state and st.session_state.search_result:
        st.divider()
        
        # 如果有搜索列表，显示返回按钮
        if 'search_results_list' in st.session_state and len(st.session_state.search_results_list) > 1:
            if st.button("⬅️ 返回搜索结果列表"):
                del st.session_state.search_result
                st.rerun()
                
        book = st.session_state.search_result
        
        with st.container(border=True):
            c1, c2 = st.columns([1, 3])
            with c1:
                st.image(book.basic_info['cover'], use_container_width=True)
            with c2:
                st.subheader(book.basic_info['标题'])
                st.markdown(f"**作者**: {book.basic_info['作者']} &nbsp;&nbsp; **状态**: {book.basic_info['连载状态']}")
                st.markdown(f"**更新**: {book.basic_info['更新时间']}")
                with st.expander("查看简介", expanded=True):
                    st.write(book.basic_info['简介'])
                
                st.markdown("###")
                if st.button("⬇️ 立即下载 (EPUB)", type="primary"):
                    download_book(book)

def download_book(book):
    """执行下载逻辑并添加到书架"""
    # 使用 st.status 创建一个持久的状态容器
    with st.status("🚀 正在初始化下载任务...", expanded=True) as status:
        try:
            st.write("正在解析章节列表...")
            progress_bar = st.progress(0)
            
            # 创建一个临时的容器适配器，因为 downloader 期望一个 container
            # 我们这里直接传递 status 容器，downloader 内部会调用 st.progress
            # 但为了更好的控制，我们可以在这里手动更新
            
            # 调用 downloader 的逻辑
            # 注意：downloader.download_novel 内部会调用 st.progress
            # 我们传入 status 作为 container
            downloader.download_novel(book, status)
            
            status.update(label="✅ 下载完成！正在处理封面...", state="running")
            
            # 检查文件是否生成
            save_dir = os.path.join(os.getcwd(), 'downloads', 'novels')
            epub_path = os.path.join(save_dir, f"{book.basic_info['标题']}.epub")
            
            if os.path.exists(epub_path):
                # 下载封面
                cover_save_path = os.path.join(os.getcwd(), 'downloads', 'pics', f"{book.book_id}_cover.jpg")
                os.makedirs(os.path.dirname(cover_save_path), exist_ok=True)
                try:
                    cover_content = crawler.get_image_content(book.basic_info['cover'], use_rate_limit=False)
                    if cover_content:
                        with open(cover_save_path, 'wb') as f:
                            f.write(cover_content)
                    else:
                        cover_save_path = None
                except Exception as e:
                    print(f"Cover download failed: {e}")
                    cover_save_path = None

                # 添加到书架
                library.add_book({
                    'book_id': book.book_id,
                    'title': book.basic_info['标题'],
                    'author': book.basic_info['作者'],
                    'cover_url': book.basic_info['cover'],
                    'file_path': epub_path,
                    'cover_path': cover_save_path
                })
                
                status.update(label="🎉 全部完成！已加入书架", state="complete", expanded=False)
                time.sleep(1)
                st.toast(f"《{book.basic_info['标题']}》下载成功！")
                
                # 延迟跳转
                time.sleep(1)
                st.session_state.page = "bookshelf"
                if 'search_result' in st.session_state:
                    del st.session_state.search_result
                st.rerun()
            else:
                status.update(label="❌ 下载失败", state="error")
                st.error(f"未找到生成的文件 {epub_path}")
                
        except Exception as e:
            status.update(label="❌ 发生错误", state="error")
            st.error(f"下载出错: {e}")

def settings_page():
    # 顶部导航区域
    c1, c2 = st.columns([6, 1])
    with c1:
        st.markdown("## ⚙️ 设置")
    with c2:
        if st.button("🏠 返回首页", key="back_home_settings", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
    
    with st.container(border=True):
        st.subheader("账号配置")
        st.caption("配置轻小说文库账号以获取更多权限")
        
        username = st.text_input('用户名', config.get('login', 'username'))
        password = st.text_input('密码', config.get('login', 'password'), type='password')
        
        if st.button("💾 保存配置", type="primary"):
            config.set('login', 'username', username)
            config.set('login', 'password', password)
            st.success("配置已保存")
            
    st.markdown("###")
    with st.container(border=True):
        st.subheader("关于")
        st.info("Wenku8 Reader v2.0.0 Optimized\n\n基于 Streamlit 构建的轻小说阅读器。")

# --- 主程序入口 ---

def main():
    local_css()
    
    # 初始化 session state
    if 'page' not in st.session_state:
        st.session_state.page = "home"  # 默认进入首页

    # 侧边栏导航逻辑
    # 如果在阅读页面，侧边栏由 reader_page 接管
    if st.session_state.page == "reader":
        reader_page()
    else:
        # 全局侧边栏
        with st.sidebar:
            st.title("📚 Wenku8 Reader")
            st.caption("v2.1.0")
            st.markdown("---")
            
            # 导航菜单
            nav_options = {
                "home": "🏠 首页介绍",
                "bookshelf": "📚 我的书架",
                "store": "🛒 书城下载",
                "settings": "⚙️ 设置"
            }
            
            # 使用 radio 模拟导航栏
            # 反向查找当前 key 对应的 label
            current_label = nav_options.get(st.session_state.page, "🏠 首页介绍")
            # 如果当前页面不在选项中（比如 reader），默认选书架
            if st.session_state.page not in nav_options:
                current_label = "📚 我的书架"
                
            selected_label = st.radio(
                "导航",
                list(nav_options.values()),
                index=list(nav_options.values()).index(current_label),
                label_visibility="collapsed"
            )
            
            # 根据选择跳转
            # 找到 label 对应的 key
            selected_key = [k for k, v in nav_options.items() if v == selected_label][0]
            
            if selected_key != st.session_state.page:
                st.session_state.page = selected_key
                st.rerun()
            
            st.markdown("---")
            st.info("💡 提示：在书城搜索时支持按书名和作者模糊搜索。")

        # 主区域路由
        if st.session_state.page == "home":
            home_page()
        elif st.session_state.page == "bookshelf":
            bookshelf_page()
        elif st.session_state.page == "store":
            store_page()
        elif st.session_state.page == "settings":
            settings_page()

if __name__ == "__main__":
    main()
