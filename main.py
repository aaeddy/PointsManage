# 班级积分管理系统（main.py）

import json
import os
import time
from datetime import datetime
import csv
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog

# 数据文件路径
DATA_FILE = 'data.json'

# 预设学生
DEFAULT_STUDENTS = [
    '张三','李四','王五','赵六','张七','李八','王九','赵十','张十一','李十二',
    '王十三','赵十四','张十五','李十六','王十七','赵十八','张十九','李二十','王二一','赵二二'
]

# 六个类别
CATEGORIES = ['课堂发言','作业完成','迟到','卫生值日','活动参与','纪律表现']

# 获取当前时间戳（秒级）
def now_ts():
    return int(time.time())

# 数据存储类，负责加载、保存数据，以及添加记录、撤销记录、导出 CSV 和生成个人报告等功能
class DataStore:
    # 初始化时尝试加载数据文件，如果失败则创建默认数据结构并保存到文件
    def __init__(self, path=DATA_FILE):
        self.path = path
        self.data = {
            'students': {},
            'history': [],
        }
        self._load()

    # 加载数据文件，如果文件不存在或读取失败，则初始化默认数据结构
    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
            except Exception:
                messagebox.showwarning('警告', '读取数据失败，将创建新数据文件。')
                self._init_defaults()
        else:
            self._init_defaults()
            self._save()

    # 初始化默认数据结构，预设学生列表，每个学生的总分和各类别分数都初始化为0
    def _init_defaults(self):
        for name in DEFAULT_STUDENTS:
            self.data['students'][name] = {'total': 0, 'breakdown': {c: 0 for c in CATEGORIES}}
        self.data['history'] = []

    def _save(self):
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def add_record(self, student, category, value, note=''):
        rec = {
            'id': now_ts(),
            'ts': now_ts(),
            'student': student,
            'category': category,
            'value': value,
            'note': note,
        }
        self.data['history'].append(rec)
        # 更新学生数据
        if student not in self.data['students']:
            self.data['students'][student] = {'total': 0, 'breakdown': {c: 0 for c in CATEGORIES}}
        self.data['students'][student]['total'] += value
        if category not in self.data['students'][student]['breakdown']:
            self.data['students'][student]['breakdown'][category] = 0
        self.data['students'][student]['breakdown'][category] += value
        self._save()
        return rec

    # 撤销上次记录，返回被撤销的记录，如果没有记录可撤销则返回 None
    def undo_last(self):
        if not self.data['history']:
            return None
        rec = self.data['history'].pop()
        student = rec['student']
        category = rec['category']
        value = rec['value']
        # 撤销对学生数据的影响
        if student in self.data['students']:
            self.data['students'][student]['total'] -= value
            if category in self.data['students'][student]['breakdown']:
                self.data['students'][student]['breakdown'][category] -= value
        self._save()
        return rec
    
    # 导出历史记录到 CSV，包含时间、学生、类别、分值、备注
    def export_csv(self, path):
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['时间','学生','类别','分值','备注'])
            for h in self.data['history']:
                t = datetime.fromtimestamp(h['ts']).strftime('%Y-%m-%d %H:%M:%S')
                writer.writerow([t, h['student'], h['category'], h['value'], h.get('note','')])

    # 生成个人成长报告，包含总积分、各维度得分和历史记录，保存为文本文件
    def student_report(self, student, path):
        s = self.data['students'].get(student)
        if not s:
            raise ValueError('找不到学生')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f'个人成长报告 - {student}\n')
            f.write(f'生成时间: {datetime.now()}\n')
            f.write(f'总积分: {s["total"]}\n\n')
            f.write('各维度得分:\n')
            for c, v in s['breakdown'].items():
                f.write(f'- {c}: {v}\n')
            f.write('\n历史记录:\n')
            for h in self.data['history']:
                if h['student'] == student:
                    t = datetime.fromtimestamp(h['ts']).strftime('%Y-%m-%d %H:%M:%S')
                    f.write(f'{t} | {h["category"]} | {h["value"]} | {h.get("note","")}\n')

# 主应用类，负责构建界面、处理用户交互，以及调用 DataStore 进行数据操作
class App:
    # 初始化应用，设置窗口标题和大小，创建 DataStore 实例，构建界面，并刷新排行榜显示
    def __init__(self, root):
        self.root = root
        root.title('班级积分管理系统')
        root.geometry('1100x600')
        self.ds = DataStore()

        self._build_ui()
        self._refresh_rank()

    # 顶部输入区：学生 + 类别 + 分值 + 备注 + 添加记录按钮 + 撤销按钮 + 导出CSV按钮 + 历史记录按钮
    def _build_ui(self):
        top = ttk.Frame(self.root)
        top.pack(fill='x', padx=8, pady=6)

        ttk.Label(top, text='学生:').pack(side='left')
        self.student_var = tk.StringVar(value=DEFAULT_STUDENTS[0])
        self.student_cb = ttk.Combobox(top, values=list(self.ds.data['students'].keys()), textvariable=self.student_var, width=12)
        self.student_cb.pack(side='left', padx=4)

        ttk.Label(top, text='类别:').pack(side='left')
        self.cat_var = tk.StringVar(value=CATEGORIES[0])
        self.cat_cb = ttk.Combobox(top, values=CATEGORIES, textvariable=self.cat_var, width=12)
        self.cat_cb.pack(side='left', padx=4)

        ttk.Label(top, text='分值:').pack(side='left')
        self.value_var = tk.StringVar(value='+1')
        self.value_entry = ttk.Entry(top, textvariable=self.value_var, width=6)
        self.value_entry.pack(side='left', padx=4)

        ttk.Label(top, text='备注:').pack(side='left')
        self.note_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.note_var, width=30).pack(side='left', padx=4)

        ttk.Button(top, text='添加记录', command=self.add_record).pack(side='left', padx=4)
        ttk.Button(top, text='撤销上次', command=self.undo).pack(side='left', padx=4)
        ttk.Button(top, text='导出CSV', command=self.export_csv).pack(side='left', padx=4)
        ttk.Button(top, text='历史记录', command=self.open_history).pack(side='left', padx=4)

        # 主界面分左右两部分：左侧排行榜，右侧图表
        main = ttk.Frame(self.root)
        main.pack(fill='both', expand=True, padx=8, pady=6)

        # 排行榜
        left = ttk.Frame(main)
        left.pack(side='left', fill='y')

        ttk.Label(left, text='积分排行榜').pack()
        # 排行榜两列：姓名 + 总分
        self.tree = ttk.Treeview(left, columns=('姓名','总分'), show='headings', height=25)
        self.tree.heading('姓名', text='姓名')
        self.tree.heading('总分', text='总分')
        self.tree.column('姓名', width=140)
        self.tree.column('总分', width=80, anchor='center')
        self.tree.pack(side='left')
        self.tree.bind('<Double-1>', self.on_tree_double)

        # 分隔符
        ttk.Frame(main, width=12).pack(side='left')

        # 右侧图表
        right = ttk.Frame(main)
        right.pack(side='left', fill='both', expand=True)

        chart_ctrl = ttk.Frame(right)
        chart_ctrl.pack(fill='x')
        self.chart_mode = tk.StringVar(value='班级柱状图')
        ttk.Radiobutton(chart_ctrl, text='班级柱状图', variable=self.chart_mode, value='班级柱状图', command=self.draw_chart).pack(side='left')
        ttk.Radiobutton(chart_ctrl, text='个人雷达图', variable=self.chart_mode, value='个人雷达图', command=self.draw_chart).pack(side='left')
        self.chart_student_var = tk.StringVar(value=DEFAULT_STUDENTS[0])
        self.chart_student_cb = ttk.Combobox(chart_ctrl, values=list(self.ds.data['students'].keys()), textvariable=self.chart_student_var, width=12)
        # 当选择学生或切换图表模式时，调用 draw_chart 方法更新图表显示
        self.chart_student_cb.bind("<<ComboboxSelected>>", self.draw_chart)
        self.chart_student_cb.pack(side='left', padx=6)

        ttk.Button(chart_ctrl, text='导出个人报告', command=self.export_personal_report).pack(side='left', padx=6)

        # 图表显示区
        self.canvas_frame = ttk.Frame(right)
        self.canvas_frame.pack(fill='both', expand=True)

        # 尝试导入 matplotlib，如果失败则显示提示信息
        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            import matplotlib.pyplot as plt
            import numpy as np
            from matplotlib import font_manager

            # matplotlib 中文字体
            zh_fonts = ['Microsoft YaHei', 'SimHei', 'WenQuanYi Micro Hei', 'Noto Sans CJK SC']
            available = {f.name for f in font_manager.fontManager.ttflist}
            for f in zh_fonts:
                if f in available:
                    plt.rcParams['font.sans-serif'] = [f]
                    break
            # 取消负号的 Unicode 问题
            plt.rcParams['axes.unicode_minus'] = False

            self.plt = plt
            self.np = np
            self.FigureCanvasTkAgg = FigureCanvasTkAgg
            self.fig = self.plt.Figure(figsize=(6,4))
            self.ax = self.fig.add_subplot(111)
            self.canvas = self.FigureCanvasTkAgg(self.fig, master=self.canvas_frame)
            self.canvas.get_tk_widget().pack(fill='both', expand=True)
        except Exception as e:
            self.plt = None
            ttk.Label(self.canvas_frame, text='未安装 matplotlib，图表功能不可用。请: pip install matplotlib numpy').pack(padx=10, pady=10)

        self.draw_chart()

    # 添加记录时，获取输入的学生、类别、分值和备注，调用 DataStore 的 add_record 方法添加记录，并刷新排行榜和图表显示
    def add_record(self):
        student = self.student_var.get().strip()
        category = self.cat_var.get().strip()
        val_text = self.value_var.get().strip()
        note = self.note_var.get().strip()
        try:
            value = int(val_text)
        except Exception:
            # 尝试去掉 + 号再转换
            try:
                value = int(val_text.replace('+',''))
            except Exception:
                messagebox.showerror('错误', '请输入整数分值，例如 +2 或 -1')
                return
        if not student or not category:
            messagebox.showerror('错误', '请选择学生和类别')
            return
        rec = self.ds.add_record(student, category, value, note)
        messagebox.showinfo('已添加', f"{student} {category} {value}分 已记录")
        self._refresh_rank()
        self.draw_chart()

    # 撤销上次记录时，调用 DataStore 的 undo_last 方法撤销记录，并刷新排行榜和图表显示
    def undo(self):
        rec = self.ds.undo_last()
        if not rec:
            messagebox.showinfo('撤销', '没有可撤销的记录')
            return
        messagebox.showinfo('已撤销', f"已撤销: {rec['student']} {rec['category']} {rec['value']}")
        self._refresh_rank()
        self.draw_chart()

    # 导出历史记录到 CSV，调用 DataStore 的 export_csv 方法，并提示用户保存位置
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            self.ds.export_csv(path)
            messagebox.showinfo('导出', f'已导出历史到 {path}')
        except Exception as e:
            messagebox.showerror('错误', str(e))

    # 导出个人成长报告，调用 DataStore 的 student_report 方法，并提示用户保存位置
    def export_personal_report(self):
        student = self.chart_student_var.get()
        if not student:
            messagebox.showerror('错误', '请选择学生')
            return
        path = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Text', '*.txt')])
        if not path:
            return
        try:
            self.ds.student_report(student, path)
            messagebox.showinfo('导出', f'已导出个人报告到 {path}')
        except Exception as e:
            messagebox.showerror('错误', str(e))

    # 打开历史记录窗口，显示所有记录的时间、学生、类别、分值和备注，使用 Treeview 显示，并提供关闭按钮
    def open_history(self):
        w = tk.Toplevel(self.root)
        w.title('历史记录')
        w.geometry('700x400')
        frame = ttk.Frame(w)
        frame.pack(fill='both', expand=True)
        cols = ('时间','学生','类别','分值','备注')
        tv = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tv.heading(c, text=c)
        tv.pack(fill='both', expand=True)
        for h in self.ds.data['history']:
            t = datetime.fromtimestamp(h['ts']).strftime('%Y-%m-%d %H:%M:%S')
            tv.insert('', 'end', values=(t, h['student'], h['category'], h['value'], h.get('note','')))
        ttk.Button(w, text='关闭', command=w.destroy).pack(pady=6)

    # 刷新排行榜显示，按照总分排序，分数高的在前；前三名加特殊背景色
    def _refresh_rank(self):
        # 刷新排行榜显示
        for i in self.tree.get_children():
            self.tree.delete(i)
        # 按总分排序，分数高的在前
        items = sorted(self.ds.data['students'].items(), key=lambda kv: kv[1]['total'], reverse=True)
        # 前三名加特殊背景色
        for idx, (name, info) in enumerate(items):
            tag = ''
            if idx == 0:
                tag = 'gold'
            elif idx == 1:
                tag = 'silver'
            elif idx == 2:
                tag = 'bronze'
            # values 第一列为姓名，第二列为总分；iid 使用姓名便于查找
            self.tree.insert('', 'end', iid=name, values=(name, info['total']), tags=(tag,))
        # 配置标签样式
        self.tree.tag_configure('gold', background='#ffd700')
        self.tree.tag_configure('silver', background='#c0c0c0')
        self.tree.tag_configure('bronze', background='#cd7f32')

    # 双击排行榜中的学生行时，弹出一个窗口显示该学生的总分和各维度分数
    def on_tree_double(self, event):
        iid = self.tree.focus()
        if not iid:
            return
        name = iid
        info = self.ds.data['students'].get(name)
        if not info:
            return
        # 打开详情窗口，显示总分和各维度分数
        w = tk.Toplevel(self.root)
        w.title(f'{name} - 详情')
        ttk.Label(w, text=f'{name} 总分: {info["total"]}').pack(pady=6)
        for c,v in info['breakdown'].items():
            ttk.Label(w, text=f'{c}: {v}').pack(anchor='w', padx=12)

    # 绘制图表的 draw_chart 方法需要接受一个 event 参数，因为它被绑定到了 Combobox 的 <<ComboboxSelected>> 事件上。
    # 这个参数在事件触发时会自动传入，但在其他地方直接调用 draw_chart() 时并不需要这个参数，因此给它一个默认值 None。
    def draw_chart(self, event=None):
        if not self.plt:
            return
        # 在绘制前清空 figure，避免累积子图导致重叠
        self.fig.clear()
        mode = self.chart_mode.get()
        # 班级柱状图需要获取所有学生的总积分，按照分数排序后绘制柱状图，X 轴为学生姓名，Y 轴为总积分
        if mode == '班级柱状图':
            ax = self.fig.add_subplot(111)
            names = []
            totals = []
            for name,info in sorted(self.ds.data['students'].items(), key=lambda kv: kv[1]['total'], reverse=True):
                names.append(name)
                totals.append(info['total'])
            ax.bar(range(len(names)), totals)
            ax.set_xticks(range(len(names)))
            ax.set_xticklabels(names, rotation=90, fontsize=8)
            ax.set_ylabel('总积分')
            ax.set_title('班级积分对比')
            self.fig.tight_layout()
        # 个人雷达图需要获取选定学生的各维度分数，计算角度并绘制雷达图
        else:
            student = self.chart_student_var.get()
            s = self.ds.data['students'].get(student)
            ax = self.fig.add_subplot(111, polar=True)
            if not s:
                ax.text(0.5,0.5,'未找到学生',ha='center')
            else:
                scores = [s['breakdown'].get(c,0) for c in CATEGORIES]
                angles = self.np.linspace(0, 2*self.np.pi, len(CATEGORIES), endpoint=False).tolist()
                scores += scores[:1]
                angles += angles[:1]
                ax.plot(angles, scores, 'o-', linewidth=2)
                ax.fill(angles, scores, alpha=0.25)
                ax.set_thetagrids([a*180/self.np.pi for a in angles[:-1]], CATEGORIES)
                ax.set_title(f'{student} 各维度得分')
        self.canvas.draw()

# 主函数，创建 Tkinter 根窗口，实例化 App 类，并启动主循环
def main():
    root = tk.Tk()
    app = App(root)
    root.mainloop()

# 程序入口，调用 main 函数启动应用
if __name__ == '__main__':
    main()