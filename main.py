import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import database
from datetime import datetime
import matplotlib
# Enforce TkAgg backend for Matplotlib integration with Tkinter
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from tkcalendar import Calendar
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# App styling constants
FONT_FAMILY = "Segoe UI"
COLOR_PRIMARY = "#1f6aa5"       # Premium Blue
COLOR_SUCCESS = "#2ebd59"       # Modern Green
COLOR_WARNING = "#e67e22"       # Modern Orange/Yellow
COLOR_ERROR = "#e74c3c"         # Modern Red
COLOR_TEXT_MUTED = "#8d99ae"    # Muted grey text
COLOR_BG_CARD = "#1a1c23"       # Sleek card background in dark mode

class CTkDatePicker(ctk.CTkFrame):
    def __init__(self, parent, placeholder_text="", width=150, height=35, **kwargs):
        super().__init__(parent, fg_color="transparent", height=height, **kwargs)
        
        # Grid layout: entry takes available width, button sits on the right
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)
        
        self.entry = ctk.CTkEntry(self, placeholder_text=placeholder_text, height=height)
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        self.btn = ctk.CTkButton(
            self, text="📅", width=height, height=height, 
            fg_color="#34495e", hover_color="#2c3e50",
            command=self.open_calendar_popup
        )
        self.btn.grid(row=0, column=1, sticky="ns")
        
    def get(self):
        return self.entry.get()
        
    def insert(self, index, text):
        self.entry.insert(index, text)
        
    def delete(self, first, last=None):
        self.entry.delete(first, last)
        
    def open_calendar_popup(self):
        # Open a modal calendar popup window
        popup = ctk.CTkToplevel(self)
        popup.title("Select Date")
        popup.geometry("300x320")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()
        
        # Center popup
        parent_win = self.winfo_toplevel()
        x = parent_win.winfo_x() + (parent_win.winfo_width() // 2) - 150
        y = parent_win.winfo_y() + (parent_win.winfo_height() // 2) - 160
        popup.geometry(f"+{x}+{y}")
        
        is_dark = (ctk.get_appearance_mode() == "Dark")
        bg_color = "#1a1c23" if is_dark else "#f1f2f6"
        text_color = "#ffffff" if is_dark else "#111111"
        sel_color = COLOR_PRIMARY
        
        popup.configure(fg_color=bg_color)
        
        current_val = self.entry.get().strip()
        year, month, day = datetime.now().year, datetime.now().month, datetime.now().day
        try:
            dt = datetime.strptime(current_val, "%Y-%m-%d")
            year, month, day = dt.year, dt.month, dt.day
        except ValueError:
            pass
            
        cal = Calendar(
            popup, 
            selectmode='day', 
            year=year, month=month, day=day,
            date_pattern='yyyy-mm-dd',
            background=sel_color, 
            foreground=text_color,
            selectbackground=sel_color,
            selectforeground='white',
            normalbackground=bg_color,
            normalforeground=text_color,
            headersbackground=bg_color,
            headersforeground=text_color,
            bordercolor='#2d313c' if is_dark else '#cccccc'
        )
        cal.pack(pady=15, padx=15, fill="both", expand=True)
        
        def on_select():
            date_str = cal.get_date()
            self.entry.delete(0, tk.END)
            self.entry.insert(0, date_str)
            popup.destroy()
            
        cal.bind("<<CalendarSelected>>", lambda e: on_select())
            
        confirm_btn = ctk.CTkButton(
            popup, text="Confirm", 
            fg_color=COLOR_PRIMARY, hover_color="#185280",
            command=on_select
        )
        confirm_btn.pack(pady=(0, 15))

class ThunderBillsApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Initialize Database
        database.init_db()
        
        # Configure Window
        self.title("Thunder Bills - Electricity Record Keeping")
        self.geometry("1160x720")
        self.minsize(1000, 650)
        
        # Center the window on the screen
        self.center_window(1160, 720)
        
        # Theme configuration
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Tracking states
        self.current_view = None
        self.editing_bill_id = None
        
        # Grid Configuration (2 Columns: Sidebar and Content)
        self.grid_columnconfigure(0, weight=0, minsize=220)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Create Sidebar
        self.create_sidebar()
        
        # Create Content Container
        self.content_container = ctk.CTkFrame(self, fg_color="transparent")
        self.content_container.grid(row=0, column=1, sticky="nsew", padx=25, pady=25)
        self.content_container.grid_columnconfigure(0, weight=1)
        self.content_container.grid_rowconfigure(0, weight=1)
        
        # Load default view (Dashboard)
        self.show_dashboard_view()

    def center_window(self, width, height):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def create_sidebar(self):
        # Sidebar Frame
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(5, weight=1) # spacer
        
        # Logo & App Title
        logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="⚡ THUNDER BILLS", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold"),
            text_color="#f1c40f"
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(30, 5))
        
        tagline_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Electricity Record System", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            text_color=COLOR_TEXT_MUTED
        )
        tagline_label.grid(row=1, column=0, padx=20, pady=(0, 30))
        
        # Navigation Buttons
        self.nav_btn_dashboard = ctk.CTkButton(
            self.sidebar_frame, 
            text="   📊   Dashboard", 
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.show_dashboard_view
        )
        self.nav_btn_dashboard.grid(row=2, column=0, padx=15, pady=8, sticky="ew")
        
        self.nav_btn_records = ctk.CTkButton(
            self.sidebar_frame, 
            text="   📋   Bills Records", 
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.show_bills_view
        )
        self.nav_btn_records.grid(row=3, column=0, padx=15, pady=8, sticky="ew")
        
        self.nav_btn_add = ctk.CTkButton(
            self.sidebar_frame, 
            text="   ➕   Record New Bill", 
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.show_add_edit_view
        )
        self.nav_btn_add.grid(row=4, column=0, padx=15, pady=8, sticky="ew")
        
        self.nav_btn_customers = ctk.CTkButton(
            self.sidebar_frame, 
            text="   👥   Customer Directory", 
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.show_customers_view
        )
        self.nav_btn_customers.grid(row=5, column=0, padx=15, pady=8, sticky="ew")
        
        # Dark/Light Mode Switch at bottom
        self.appearance_mode_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Appearance Mode:", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=11),
            text_color=COLOR_TEXT_MUTED
        )
        self.appearance_mode_label.grid(row=6, column=0, padx=20, pady=(10, 0), sticky="w")
        
        self.appearance_mode_optionemenu = ctk.CTkOptionMenu(
            self.sidebar_frame, 
            values=["Dark", "Light", "System"],
            command=self.change_appearance_mode,
            height=30
        )
        self.appearance_mode_optionemenu.grid(row=7, column=0, padx=15, pady=(5, 20), sticky="ew")

    def change_appearance_mode(self, new_appearance_mode):
        ctk.set_appearance_mode(new_appearance_mode)
        # Redraw current view to update charts theme
        if self.current_view == "dashboard":
            self.show_dashboard_view()

    def update_sidebar_selection(self, active_btn):
        # Reset all button colors
        buttons = [self.nav_btn_dashboard, self.nav_btn_records, self.nav_btn_add, self.nav_btn_customers]
        for btn in buttons:
            if btn == active_btn:
                btn.configure(fg_color=COLOR_PRIMARY, hover_color="#185280")
            else:
                btn.configure(fg_color="transparent", hover_color=("#e5e5e5", "#2d313c"))

    def clear_content_container(self):
        for widget in self.content_container.winfo_children():
            widget.destroy()

    # ==========================================
    # VIEW: DASHBOARD
    # ==========================================
    def show_dashboard_view(self):
        self.current_view = "dashboard"
        self.update_sidebar_selection(self.nav_btn_dashboard)
        self.clear_content_container()
        
        # Query Database Stats
        stats = database.get_dashboard_stats()
        
        # Dashboard Main Frame
        dashboard_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        dashboard_frame.grid(row=0, column=0, sticky="nsew")
        dashboard_frame.grid_columnconfigure(0, weight=1)
        dashboard_frame.grid_rowconfigure(1, weight=1) # charts row takes weight
        
        # 1. Header Row
        header_frame = ctk.CTkFrame(dashboard_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header_frame.grid_columnconfigure(0, weight=1)
        
        title_label = ctk.CTkLabel(
            header_frame, 
            text="System Overview", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, sticky="w")
        
        date_label = ctk.CTkLabel(
            header_frame, 
            text=datetime.now().strftime("%A, %B %d, %Y"), 
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            text_color=COLOR_TEXT_MUTED
        )
        date_label.grid(row=0, column=1, sticky="e")
        
        # 2. Stats Grid Row (4 cards)
        stats_frame = ctk.CTkFrame(dashboard_frame, fg_color="transparent")
        stats_frame.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        for col in range(4):
            stats_frame.grid_columnconfigure(col, weight=1, uniform="stats_cols")
            
        # Card 1: Total Bills
        self.create_stat_card(
            stats_frame, col=0, title="Total Bills", 
            value=str(stats['total_bills']), icon="📋", color=COLOR_PRIMARY
        )
        
        # Card 2: Total Revenue
        self.create_stat_card(
            stats_frame, col=1, title="Total Billed Amount", 
            value=f"₹ {stats['total_amount']:,}", icon="💰", color=COLOR_SUCCESS
        )
        
        # Card 3: Paid Collection
        self.create_stat_card(
            stats_frame, col=2, title="Paid Collection", 
            value=f"₹ {stats['paid_amount']:,}", icon="✅", color="#27ae60"
        )
        
        # Card 4: Overdue & Outstanding
        overdue_text = f"₹ {stats['unpaid_amount']:,} ({stats['overdue_bills']} Overdue)"
        self.create_stat_card(
            stats_frame, col=3, title="Outstanding Bills", 
            value=overdue_text, icon="⚠️", color=COLOR_ERROR
        )

        # 3. Charts Area (2 Column Layout)
        charts_frame = ctk.CTkFrame(dashboard_frame, fg_color="transparent")
        charts_frame.grid(row=2, column=0, sticky="nsew")
        charts_frame.grid_columnconfigure(0, weight=3, uniform="charts")
        charts_frame.grid_columnconfigure(1, weight=2, uniform="charts")
        charts_frame.grid_rowconfigure(0, weight=1)
        
        # Chart 1 Frame: Monthly billing trend
        trend_card = ctk.CTkFrame(charts_frame, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        trend_card.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        trend_card.grid_columnconfigure(0, weight=1)
        trend_card.grid_rowconfigure(1, weight=1)
        
        trend_title = ctk.CTkLabel(
            trend_card, text="Monthly Billing Trends", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold")
        )
        trend_title.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        # Chart 2 Frame: Payment Status share
        share_card = ctk.CTkFrame(charts_frame, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        share_card.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        share_card.grid_columnconfigure(0, weight=1)
        share_card.grid_rowconfigure(1, weight=1)
        
        share_title = ctk.CTkLabel(
            share_card, text="Payment Status Breakdown", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold")
        )
        share_title.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        # Draw Matplotlib Graphs
        self.draw_charts(trend_card, share_card, stats)

    def create_stat_card(self, parent, col, title, value, icon, color):
        card = ctk.CTkFrame(parent, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        card.grid(row=0, column=col, padx=5, sticky="ew")
        
        # Header layout (Icon on right)
        card.grid_columnconfigure(0, weight=1)
        card.grid_columnconfigure(1, weight=0)
        
        title_lbl = ctk.CTkLabel(
            card, text=title, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"), 
            text_color=COLOR_TEXT_MUTED
        )
        title_lbl.grid(row=0, column=0, padx=15, pady=(15, 2), sticky="w")
        
        val_lbl = ctk.CTkLabel(
            card, text=value, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold")
        )
        val_lbl.grid(row=1, column=0, padx=15, pady=(0, 15), sticky="w")
        
        icon_lbl = ctk.CTkLabel(
            card, text=icon, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=24),
            text_color=color
        )
        icon_lbl.grid(row=0, column=1, rowspan=2, padx=15, pady=15, sticky="e")

    def draw_charts(self, trend_container, share_container, stats):
        monthly_data = database.get_monthly_billing_data()
        
        # Dark Theme adaptation for matplotlib
        is_dark = (ctk.get_appearance_mode() == "Dark")
        bg_color = "#1a1c23" if is_dark else "#fcfcfc"
        text_color = "#ffffff" if is_dark else "#111111"
        grid_color = "#2d313c" if is_dark else "#e5e5e5"
        
        plt.rcParams['text.color'] = text_color
        plt.rcParams['axes.labelcolor'] = text_color
        plt.rcParams['xtick.color'] = text_color
        plt.rcParams['ytick.color'] = text_color
        
        # ---- Chart 1: Bar Trend Chart ----
        fig1, ax1 = plt.subplots(figsize=(5.5, 3), facecolor=bg_color)
        ax1.set_facecolor(bg_color)
        
        if monthly_data:
            months = [d['label'] for d in monthly_data]
            amounts = [d['amount'] for d in monthly_data]
            bars = ax1.bar(months, amounts, color=COLOR_PRIMARY, width=0.5, edgecolor=None, zorder=3)
            # Add grid lines
            ax1.grid(axis='y', linestyle='--', alpha=0.5, color=grid_color, zorder=0)
            # Annotate bars
            for bar in bars:
                height = bar.get_height()
                ax1.annotate(f'₹{int(height):,}',
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3),  # 3 points vertical offset
                            textcoords="offset points",
                            ha='center', va='bottom', fontsize=8, color=text_color)
        else:
            ax1.text(0.5, 0.5, "No billing records found yet.\nAdd bills to see charts.", 
                     ha='center', va='center', fontsize=12, transform=ax1.transAxes)
                     
        ax1.spines['top'].set_visible(False)
        ax1.spines['right'].set_visible(False)
        ax1.spines['left'].set_color(grid_color)
        ax1.spines['bottom'].set_color(grid_color)
        plt.tight_layout()
        
        canvas1 = FigureCanvasTkAgg(fig1, master=trend_container)
        canvas1.draw()
        canvas1.get_tk_widget().grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        
        # ---- Chart 2: Pie Share Chart ----
        fig2, ax2 = plt.subplots(figsize=(4, 3), facecolor=bg_color)
        ax2.set_facecolor(bg_color)
        
        paid_amt = stats['paid_amount']
        unpaid_amt = stats['unpaid_amount']
        
        if paid_amt > 0 or unpaid_amt > 0:
            labels = ['Paid', 'Outstanding']
            sizes = [paid_amt, unpaid_amt]
            colors = [COLOR_SUCCESS, COLOR_ERROR]
            
            wedges, texts, autotexts = ax2.pie(
                sizes, labels=labels, autopct='%1.1f%%',
                startangle=140, colors=colors, 
                textprops=dict(color=text_color),
                wedgeprops=dict(width=0.4, edgecolor=bg_color, linewidth=2) # Donut style
            )
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_weight('bold')
        else:
            ax2.text(0.5, 0.5, "No amount stats.", ha='center', va='center', fontsize=12, transform=ax2.transAxes)
            
        plt.tight_layout()
        canvas2 = FigureCanvasTkAgg(fig2, master=share_container)
        canvas2.draw()
        canvas2.get_tk_widget().grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

    # ==========================================
    # VIEW: BILLS RECORDS
    # ==========================================
    def show_bills_view(self):
        self.current_view = "records"
        self.update_sidebar_selection(self.nav_btn_records)
        self.clear_content_container()
        
        # Main Frame
        records_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        records_frame.grid(row=0, column=0, sticky="nsew")
        records_frame.grid_columnconfigure(0, weight=1)
        records_frame.grid_rowconfigure(1, weight=1) # Table takes space
        
        # 1. Header Toolbar
        toolbar_frame = ctk.CTkFrame(records_frame, fg_color="transparent")
        toolbar_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        toolbar_frame.grid_columnconfigure(0, weight=1) # Search expands
        
        # Search Entry
        self.search_entry = ctk.CTkEntry(
            toolbar_frame, 
            placeholder_text="🔍 Search Customer Name, Phone, or Account No...",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            height=35
        )
        self.search_entry.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_bills_table_data())
        
        # Filter Status Dropdown
        self.filter_status_var = ctk.StringVar(value="All Statuses")
        filter_status = ctk.CTkOptionMenu(
            toolbar_frame,
            variable=self.filter_status_var,
            values=["All Statuses", "Paid", "Unpaid", "Overdue"],
            command=lambda v: self.load_bills_table_data(),
            width=130,
            height=35
        )
        filter_status.grid(row=0, column=1, padx=(0, 10), sticky="w")
        
        # Sort Dropdown
        self.sort_by_var = ctk.StringVar(value="Due Date (Newest)")
        sort_menu = ctk.CTkOptionMenu(
            toolbar_frame,
            variable=self.sort_by_var,
            values=["Due Date (Newest)", "Due Date (Oldest)", "Amount (High-Low)", "Amount (Low-High)", "Customer Name"],
            command=lambda v: self.load_bills_table_data(),
            width=170,
            height=35
        )
        sort_menu.grid(row=0, column=2, padx=(0, 10), sticky="w")
        
        # Export Excel Button
        export_btn = ctk.CTkButton(
            toolbar_frame,
            text=" 📥 Export Excel ",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color="#107c41",
            hover_color="#0b592e",
            command=self.export_bills_to_excel,
            height=35
        )
        export_btn.grid(row=0, column=3, padx=(0, 10), sticky="e")
        
        # Add Record Button
        add_btn = ctk.CTkButton(
            toolbar_frame,
            text=" ➕ Add Bill ",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=COLOR_PRIMARY,
            hover_color="#185280",
            command=self.show_add_edit_view,
            height=35
        )
        add_btn.grid(row=0, column=4, sticky="e")
        
        # 2. Table Container
        self.table_card = ctk.CTkFrame(records_frame, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        self.table_card.grid(row=1, column=0, sticky="nsew")
        self.table_card.grid_columnconfigure(0, weight=1)
        self.table_card.grid_rowconfigure(1, weight=1)
        
        # Table Header Labels Row
        self.create_table_headers(self.table_card)
        
        # Table Scrollable Frame
        self.table_scroll_frame = ctk.CTkScrollableFrame(self.table_card, fg_color="transparent", corner_radius=0)
        self.table_scroll_frame.grid(row=1, column=0, sticky="nsew", padx=1, pady=(0, 5))
        self.table_scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Load initial data
        self.load_bills_table_data()

    def create_table_headers(self, parent):
        header_row = ctk.CTkFrame(parent, fg_color="#242834", height=40, corner_radius=0)
        header_row.grid(row=0, column=0, sticky="ew", padx=1, pady=1)
        header_row.grid_propagate(False)
        
        # Column Weights configurations
        columns = [
            ("Bill ID", 0.08),
            ("Customer Name & Phone", 0.28),
            ("Account No", 0.12),
            ("Billing Cycle", 0.22),
            ("Amount", 0.12),
            ("Status", 0.10),
            ("Actions", 0.08)
        ]
        
        curr_x_rel = 0.0
        for title, weight in columns:
            lbl = ctk.CTkLabel(
                header_row, 
                text=title, 
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLOR_TEXT_MUTED,
                anchor="w" if title != "Actions" and title != "Status" else "center"
            )
            lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w" if title != "Actions" and title != "Status" else "center", relwidth=weight - 0.02)
            if title == "Actions" or title == "Status":
                lbl.place(relx=curr_x_rel + weight/2, rely=0.5, anchor="center")
            curr_x_rel += weight

    def load_bills_table_data(self):
        # Clear existing scroll container rows
        for widget in self.table_scroll_frame.winfo_children():
            widget.destroy()
            
        search_query = self.search_entry.get()
        filter_status = self.filter_status_var.get()
        sort_by = self.sort_by_var.get()
        
        # Map Display Filter to SQL Filter
        sql_filter = None if filter_status == "All Statuses" else filter_status
        
        bills = database.get_all_bills(
            search_query=search_query, 
            filter_status=sql_filter, 
            sort_by=sort_by
        )
        
        if not bills:
            no_data_label = ctk.CTkLabel(
                self.table_scroll_frame,
                text="No records match your search filter criteria.",
                font=ctk.CTkFont(family=FONT_FAMILY, size=14, slant="italic"),
                text_color=COLOR_TEXT_MUTED
            )
            no_data_label.pack(pady=40)
            return

        # Width configuration mapped exactly to headers
        col_w = [0.08, 0.28, 0.12, 0.22, 0.12, 0.10, 0.08]
        
        current_date_str = datetime.now().strftime("%Y-%m-%d")
        
        for idx, bill in enumerate(bills):
            # Alternate row background colors for better visual rhythm
            bg_row = COLOR_BG_CARD if idx % 2 == 0 else "#20232b"
            
            row_frame = ctk.CTkFrame(
                self.table_scroll_frame, 
                fg_color=bg_row, 
                height=55, 
                corner_radius=6,
                border_width=1,
                border_color="#23262f"
            )
            row_frame.pack(fill="x", pady=3, ipady=5)
            row_frame.grid_propagate(False)
            
            curr_x_rel = 0.0
            
            # 1. Bill ID Column
            id_lbl = ctk.CTkLabel(
                row_frame, 
                text=f"#{bill['bill_id']}", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                anchor="w"
            )
            id_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[0] - 0.02)
            curr_x_rel += col_w[0]
            
            # 2. Customer Name & Phone
            name_phone_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
            name_phone_frame.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[1] - 0.02)
            
            name_lbl = ctk.CTkLabel(
                name_phone_frame, 
                text=bill['name'], 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                anchor="w"
            )
            name_lbl.pack(anchor="w", fill="x")
            
            phone_lbl = ctk.CTkLabel(
                name_phone_frame, 
                text=bill['phone'], 
                font=ctk.CTkFont(family=FONT_FAMILY, size=11), 
                text_color=COLOR_TEXT_MUTED,
                anchor="w"
            )
            phone_lbl.pack(anchor="w", fill="x")
            curr_x_rel += col_w[1]
            
            # 3. Account Number (bill_no)
            acct_lbl = ctk.CTkLabel(
                row_frame, 
                text=str(bill['bill_no']), 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                anchor="w"
            )
            acct_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[2] - 0.02)
            curr_x_rel += col_w[2]
            
            # 4. Billing Cycle (Start -> Due)
            cycle_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
            cycle_frame.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[3] - 0.02)
            
            start_date_obj = datetime.strptime(bill['start_date'], "%Y-%m-%d")
            due_date_obj = datetime.strptime(bill['due_date'], "%Y-%m-%d")
            nice_start = start_date_obj.strftime("%b %d, %Y")
            nice_due = due_date_obj.strftime("%b %d, %Y")
            
            cycle_lbl = ctk.CTkLabel(
                cycle_frame, 
                text=f"{nice_start} to {nice_due}", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                anchor="w"
            )
            cycle_lbl.pack(anchor="w", fill="x")
            curr_x_rel += col_w[3]
            
            # 5. Amount
            amt_lbl = ctk.CTkLabel(
                row_frame, 
                text=f"₹ {bill['amount']:,}", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                anchor="w"
            )
            amt_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[4] - 0.02)
            curr_x_rel += col_w[4]
            
            # 6. Status OptionMenu
            actual_status = bill['status']
            if actual_status == "Unpaid":
                if bill['due_date'] < current_date_str:
                    actual_status = "Overdue"
            
            badge_color = COLOR_SUCCESS if actual_status == "Paid" else (COLOR_WARNING if actual_status == "Unpaid" else COLOR_ERROR)
            badge_bg = "#1e3d2f" if actual_status == "Paid" else ("#3d311b" if actual_status == "Unpaid" else "#422023")
            
            status_var = ctk.StringVar(value=bill['status'])
            status_menu = ctk.CTkOptionMenu(
                row_frame, 
                values=["Unpaid", "Paid"],
                variable=status_var,
                font=ctk.CTkFont(family=FONT_FAMILY, size=10, weight="bold"),
                text_color=badge_color,
                fg_color=badge_bg,
                button_color=badge_bg,
                button_hover_color=badge_bg,
                corner_radius=6,
                width=85,
                height=24,
                dynamic_resizing=False
            )
            
            def make_status_callback(bid=bill['bill_id'], b_due=bill['due_date'], menu_w=status_menu):
                return lambda new_val: self.on_inline_status_change(new_val, bid, b_due, menu_w)
                
            status_menu.configure(command=make_status_callback())
            status_menu.place(relx=curr_x_rel + col_w[5]/2, rely=0.5, anchor="center")
            curr_x_rel += col_w[5]
            
            # 7. Actions Button Frame
            actions_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
            actions_frame.place(relx=curr_x_rel + col_w[6]/2, rely=0.5, anchor="center")
            
            edit_btn = ctk.CTkButton(
                actions_frame, 
                text="✏️", 
                width=26, 
                height=26, 
                fg_color="#34495e", 
                hover_color="#2c3e50",
                command=lambda b=bill: self.show_add_edit_view(b)
            )
            edit_btn.pack(side="left", padx=2)
            
            del_btn = ctk.CTkButton(
                actions_frame, 
                text="🗑️", 
                width=26, 
                height=26, 
                fg_color="#c0392b", 
                hover_color="#962d22",
                command=lambda bid=bill['bill_id']: self.confirm_delete_bill(bid)
            )
            del_btn.pack(side="left", padx=2)

    def confirm_delete_bill(self, bill_id):
        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to delete bill record #{bill_id}?\nThis action cannot be undone."):
            try:
                database.delete_bill(bill_id)
                self.load_bills_table_data()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete record: {e}")

    def on_inline_status_change(self, new_val, bill_id, due_date, menu_widget):
        current_date_str = datetime.now().strftime("%Y-%m-%d")
        try:
            database.update_bill_status(bill_id, new_val)
            
            # Re-determine visual status (Overdue vs Unpaid)
            actual_status = new_val
            if actual_status == "Unpaid" and due_date < current_date_str:
                actual_status = "Overdue"
                
            # Compute new colors
            badge_color = COLOR_SUCCESS if actual_status == "Paid" else (COLOR_WARNING if actual_status == "Unpaid" else COLOR_ERROR)
            badge_bg = "#1e3d2f" if actual_status == "Paid" else ("#3d311b" if actual_status == "Unpaid" else "#422023")
            
            # Update menu widget colors
            menu_widget.configure(
                text_color=badge_color,
                fg_color=badge_bg,
                button_color=badge_bg,
                button_hover_color=badge_bg
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update status: {e}")

    def export_bills_to_excel(self):
        try:
            search_query = self.search_entry.get()
            filter_status = self.filter_status_var.get()
            sort_by = self.sort_by_var.get()
            sql_filter = None if filter_status == "All Statuses" else filter_status
            
            bills = database.get_all_bills(
                search_query=search_query, 
                filter_status=sql_filter, 
                sort_by=sort_by
            )
            
            if not bills:
                messagebox.showwarning("No Data", "There is no data to export matching your search filters.")
                return
                
            file_path = filedialog.asksaveasfilename(
                title="Save Bills Report",
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                initialfile=f"bills_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            )
            
            if not file_path:
                return
                
            # Create Workbook
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Bills Records"
            
            ws.views.sheetView[0].showGridLines = True
            
            headers = ["Bill ID", "Customer Name", "Phone", "Account Number", "Start Date", "Due Date", "Total Amount (INR)", "Status"]
            ws.append(headers)
            
            # Style header row
            header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            header_fill = PatternFill(fill_type="solid", start_color="107C41", end_color="107C41")
            header_align = Alignment(horizontal="center", vertical="center")
            
            thin_border = Border(
                left=Side(style='thin', color='DDDDDD'),
                right=Side(style='thin', color='DDDDDD'),
                top=Side(style='thin', color='DDDDDD'),
                bottom=Side(style='thin', color='DDDDDD')
            )
            
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border
            
            ws.row_dimensions[1].height = 25
            
            # Append rows
            row_font = Font(name="Segoe UI", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            align_left = Alignment(horizontal="left", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            
            for bill in bills:
                try:
                    s_dt = datetime.strptime(bill['start_date'], "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    s_dt = bill['start_date']
                    
                try:
                    d_dt = datetime.strptime(bill['due_date'], "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    d_dt = bill['due_date']
                
                amount = int(bill['amount'])
                
                ws.append([
                    f"#{bill['bill_id']}",
                    bill['name'],
                    bill['phone'],
                    bill['bill_no'],
                    s_dt,
                    d_dt,
                    amount,
                    bill['status']
                ])
                
            # Style data rows
            for row_idx in range(2, len(bills) + 2):
                ws.row_dimensions[row_idx].height = 20
                for col_idx in range(1, len(headers) + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.font = row_font
                    cell.border = thin_border
                    
                    if col_idx in [1, 3, 4, 5, 6, 8]:
                        cell.alignment = align_center
                    elif col_idx == 7:
                        cell.alignment = align_right
                        cell.number_format = '"₹"#,##0'
                    else:
                        cell.alignment = align_left
                        
                    if col_idx == 8:
                        if cell.value == "Paid":
                            cell.font = Font(name="Segoe UI", size=10, bold=True, color="1E4D2B")
                            cell.fill = PatternFill(fill_type="solid", start_color="E2F0D9", end_color="E2F0D9")
                        else:
                            cell.font = Font(name="Segoe UI", size=10, bold=True, color="C0392B")
                            cell.fill = PatternFill(fill_type="solid", start_color="FCE4D6", end_color="FCE4D6")
            
            # Auto-fit column widths
            for col in ws.columns:
                max_len = 0
                for cell in col:
                    val = str(cell.value or '')
                    if cell.number_format == '"₹"#,##0':
                        val = f"₹ {val}"
                    if len(val) > max_len:
                        max_len = len(val)
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
                
            wb.save(file_path)
            messagebox.showinfo("Export Successful", f"Bills records successfully exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred while exporting data: {e}")

    def export_customers_to_excel(self):
        try:
            search_query = self.cust_search_entry.get()
            customers = database.get_unique_customers(search_query=search_query)
            
            if not customers:
                messagebox.showwarning("No Data", "There is no customer data to export.")
                return
                
            file_path = filedialog.asksaveasfilename(
                title="Save Customer Directory",
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                initialfile=f"customer_directory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            )
            
            if not file_path:
                return
                
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Customer Directory"
            
            ws.views.sheetView[0].showGridLines = True
            
            headers = ["Customer Name", "Phone", "Account Number (bill_no)", "Total Bills Recorded", "Total Amount Billed (INR)", "Latest Bill Due Date"]
            ws.append(headers)
            
            # Header styling
            header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            header_fill = PatternFill(fill_type="solid", start_color="107C41", end_color="107C41")
            header_align = Alignment(horizontal="center", vertical="center")
            
            thin_border = Border(
                left=Side(style='thin', color='DDDDDD'),
                right=Side(style='thin', color='DDDDDD'),
                top=Side(style='thin', color='DDDDDD'),
                bottom=Side(style='thin', color='DDDDDD')
            )
            
            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border
                
            ws.row_dimensions[1].height = 25
            
            row_font = Font(name="Segoe UI", size=10)
            align_center = Alignment(horizontal="center", vertical="center")
            align_left = Alignment(horizontal="left", vertical="center")
            align_right = Alignment(horizontal="right", vertical="center")
            
            for cust in customers:
                due_date_str = cust['latest_due_date'] if cust['latest_due_date'] else "N/A"
                ws.append([
                    cust['name'],
                    cust['phone'],
                    cust['bill_no'],
                    cust['total_bills'],
                    int(cust['total_amount']),
                    due_date_str
                ])
                
            for row_idx in range(2, len(customers) + 2):
                ws.row_dimensions[row_idx].height = 20
                for col_idx in range(1, len(headers) + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.font = row_font
                    cell.border = thin_border
                    
                    if col_idx in [2, 3, 4, 6]:
                        cell.alignment = align_center
                    elif col_idx == 5:
                        cell.alignment = align_right
                        cell.number_format = '"₹"#,##0'
                    else:
                        cell.alignment = align_left
                        
            # Auto-fit column widths
            for col in ws.columns:
                max_len = 0
                for cell in col:
                    val = str(cell.value or '')
                    if cell.number_format == '"₹"#,##0':
                        val = f"₹ {val}"
                    if len(val) > max_len:
                        max_len = len(val)
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
                
            wb.save(file_path)
            messagebox.showinfo("Export Successful", f"Customer directory successfully exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred while exporting data: {e}")

    # ==========================================
    # VIEW: ADD/EDIT BILL
    # ==========================================
    def show_add_edit_view(self, bill_to_edit=None, prefill_customer=None):
        self.current_view = "add_edit"
        self.update_sidebar_selection(self.nav_btn_add)
        self.clear_content_container()
        
        # Set edit mode
        if bill_to_edit:
            self.editing_bill_id = bill_to_edit['bill_id']
            form_title = f"Edit Bill Record #{self.editing_bill_id}"
            btn_save_text = "Update Bill Record"
        else:
            self.editing_bill_id = None
            form_title = "Record Customer Electricity Bill"
            btn_save_text = "Save Bill Record"
            
        # Form Container Card
        form_card = ctk.CTkFrame(self.content_container, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        form_card.pack(fill="both", expand=True, padx=40, pady=20)
        
        form_card.grid_columnconfigure(0, weight=1)
        form_card.grid_columnconfigure(1, weight=1)
        
        # Title Label
        title_lbl = ctk.CTkLabel(
            form_card, 
            text=form_title, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=20, weight="bold")
        )
        title_lbl.grid(row=0, column=0, columnspan=2, padx=30, pady=(30, 25), sticky="w")
        
        # Left Side Fields: Customer Details
        cust_section_lbl = ctk.CTkLabel(
            form_card, text="1. Customer Profile Details",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLOR_PRIMARY
        )
        cust_section_lbl.grid(row=1, column=0, padx=30, pady=(0, 10), sticky="w")
        
        # Dropdown to select registered customer
        self.lbl_select_cust = ctk.CTkLabel(form_card, text="Select Registered Account", font=ctk.CTkFont(family=FONT_FAMILY, size=12))
        self.lbl_select_cust.grid(row=2, column=0, padx=30, pady=(0, 2), sticky="w")
        
        self.registered_customers = database.get_unique_customers()
        options = ["-- Select Registered Account --"]
        for c in self.registered_customers:
            options.append(f"{c['bill_no']} - {c['name']}")
            
        self.combo_select_customer = ctk.CTkComboBox(
            form_card, 
            values=options, 
            height=35,
            command=self.on_customer_combobox_changed
        )
        self.combo_select_customer.grid(row=3, column=0, padx=30, pady=(0, 15), sticky="ew")
        
        # Field: Bill Account No (bill_no)
        ctk.CTkLabel(form_card, text="Account/Meter Number (bill_no) *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=4, column=0, padx=30, pady=(0, 2), sticky="w")
        self.entry_bill_no = ctk.CTkEntry(form_card, placeholder_text="e.g. 5001", height=35)
        self.entry_bill_no.grid(row=5, column=0, padx=30, pady=(0, 15), sticky="ew")
        self.entry_bill_no.bind("<KeyRelease>", self.on_bill_no_changed)
        
        # Field: Customer Name
        ctk.CTkLabel(form_card, text="Customer Name *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=6, column=0, padx=30, pady=(0, 2), sticky="w")
        self.entry_name = ctk.CTkEntry(form_card, placeholder_text="Enter customer full name", height=35)
        self.entry_name.grid(row=7, column=0, padx=30, pady=(0, 15), sticky="ew")
        # Field: Phone Number
        ctk.CTkLabel(form_card, text="Phone Number *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=8, column=0, padx=30, pady=(0, 2), sticky="w")
        self.entry_phone = ctk.CTkEntry(form_card, placeholder_text="Enter 10-digit number", height=35)
        self.entry_phone.grid(row=9, column=0, padx=30, pady=(0, 15), sticky="ew")
        
        # Right Side Fields: Bill Cycle & Financials
        bill_section_lbl = ctk.CTkLabel(
            form_card, text="2. Electricity Billing details",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            text_color=COLOR_PRIMARY
        )
        bill_section_lbl.grid(row=1, column=1, padx=30, pady=(0, 10), sticky="w")
        
        # Field: Start Date
        ctk.CTkLabel(form_card, text="Billing Cycle Start Date (YYYY-MM-DD) *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=2, column=1, padx=30, pady=(0, 2), sticky="w")
        self.entry_start_date = CTkDatePicker(form_card, placeholder_text="e.g. 2026-06-01", height=35)
        self.entry_start_date.grid(row=3, column=1, padx=30, pady=(0, 15), sticky="ew")
        
        # Field: Due Date
        ctk.CTkLabel(form_card, text="Payment Due Date (YYYY-MM-DD) *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=4, column=1, padx=30, pady=(0, 2), sticky="w")
        self.entry_due_date = CTkDatePicker(form_card, placeholder_text="e.g. 2026-06-20", height=35)
        self.entry_due_date.grid(row=5, column=1, padx=30, pady=(0, 15), sticky="ew")
        
        # Field: Base Bill Amount
        ctk.CTkLabel(form_card, text="Base Bill Amount (INR) *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=6, column=1, padx=30, pady=(0, 2), sticky="w")
        self.entry_base_amount = ctk.CTkEntry(form_card, placeholder_text="Enter utility bill amount", height=35)
        self.entry_base_amount.grid(row=7, column=1, padx=30, pady=(0, 15), sticky="ew")
        self.entry_base_amount.bind("<KeyRelease>", self.on_base_amount_changed)
        
        # Field: Service Charge
        ctk.CTkLabel(form_card, text="Service Charge (INR) [₹10 per ₹1000]", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=8, column=1, padx=30, pady=(0, 2), sticky="w")
        self.entry_service_charge = ctk.CTkEntry(form_card, placeholder_text="Service charge", height=35)
        self.entry_service_charge.grid(row=9, column=1, padx=30, pady=(0, 15), sticky="ew")
        self.entry_service_charge.bind("<KeyRelease>", self.on_service_charge_changed)
        
        # Field: Total Amount
        ctk.CTkLabel(form_card, text="Total Amount to Collect (INR)", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).grid(row=10, column=1, padx=30, pady=(0, 2), sticky="w")
        self.entry_total_amount = ctk.CTkEntry(form_card, placeholder_text="Total collection amount", height=35, state="disabled")
        self.entry_total_amount.grid(row=11, column=1, padx=30, pady=(0, 15), sticky="ew")
        
        # Move Payment Status to Left Column at Row 10 & 11
        status_lbl = ctk.CTkLabel(form_card, text="Payment Status *", font=ctk.CTkFont(family=FONT_FAMILY, size=12))
        status_lbl.grid(row=10, column=0, padx=30, pady=(0, 2), sticky="w")
        self.combo_status = ctk.CTkOptionMenu(form_card, values=["Unpaid", "Paid"], height=35)
        self.combo_status.grid(row=11, column=0, padx=30, pady=(0, 15), sticky="ew")
        
        # Auto-fill Indicator Label
        self.autofill_indicator = ctk.CTkLabel(
            form_card, text="", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=11, slant="italic"),
            text_color=COLOR_SUCCESS
        )
        self.autofill_indicator.grid(row=12, column=0, columnspan=2, padx=30, pady=5, sticky="w")
        
        # Buttons Row (At the bottom)
        buttons_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        buttons_frame.grid(row=13, column=0, columnspan=2, padx=30, pady=(20, 30), sticky="ew")
        
        save_btn = ctk.CTkButton(
            buttons_frame, text=btn_save_text, 
            font=ctk.CTkFont(family=FONT_FAMILY, size=14, weight="bold"),
            fg_color=COLOR_PRIMARY, hover_color="#185280",
            command=self.save_bill_form,
            height=40, width=160
        )
        save_btn.pack(side="left", padx=(0, 15))
        
        cancel_btn = ctk.CTkButton(
            buttons_frame, text="Cancel / Go Back", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            fg_color="#34495e", hover_color="#2c3e50",
            command=self.show_bills_view,
            height=40, width=160
        )
        cancel_btn.pack(side="left")
        
        # Set Default Dates on Load if creating new
        if not bill_to_edit:
            today = datetime.now()
            default_start = today.replace(day=1).strftime("%Y-%m-%d")
            default_due = today.strftime("%Y-%m-%d")
            self.entry_start_date.insert(0, default_start)
            self.entry_due_date.insert(0, default_due)
            
            # If prefill customer is passed
            if prefill_customer:
                combobox_val = f"{prefill_customer['bill_no']} - {prefill_customer['name']}"
                self.combo_select_customer.set(combobox_val)
                self.entry_bill_no.insert(0, str(prefill_customer['bill_no']))
                self.entry_name.insert(0, prefill_customer['name'])
                self.entry_phone.insert(0, prefill_customer['phone'])
                self.autofill_indicator.configure(
                    text=f"✨ Assigned to registered account #{prefill_customer['bill_no']} ({prefill_customer['name']})",
                    text_color=COLOR_SUCCESS
                )
        else:
            # Populate form with current values when editing
            self.combo_select_customer.configure(state="disabled")
            self.entry_bill_no.insert(0, str(bill_to_edit['bill_no']))
            self.entry_name.insert(0, bill_to_edit['name'])
            self.entry_phone.insert(0, bill_to_edit['phone'])
            self.entry_start_date.insert(0, bill_to_edit['start_date'])
            self.entry_due_date.insert(0, bill_to_edit['due_date'])
            
            # Reverse-calculate Base and Service Charge from Total Amount
            base, service = self.split_total_amount(bill_to_edit['amount'])
            self.entry_base_amount.insert(0, str(base))
            self.entry_service_charge.insert(0, str(service))
            
            self.entry_total_amount.configure(state="normal")
            self.entry_total_amount.insert(0, str(bill_to_edit['amount']))
            self.entry_total_amount.configure(state="disabled")
            self.combo_status.set(bill_to_edit['status'])

    def on_customer_combobox_changed(self, choice):
        if choice == "-- Select Registered Account --":
            self.entry_bill_no.delete(0, tk.END)
            self.entry_name.delete(0, tk.END)
            self.entry_phone.delete(0, tk.END)
            self.autofill_indicator.configure(text="")
        else:
            try:
                b_no = int(choice.split(" - ")[0])
                prof = next((c for c in self.registered_customers if c['bill_no'] == b_no), None)
                if prof:
                    self.entry_bill_no.delete(0, tk.END)
                    self.entry_bill_no.insert(0, str(prof['bill_no']))
                    self.entry_name.delete(0, tk.END)
                    self.entry_name.insert(0, prof['name'])
                    self.entry_phone.delete(0, tk.END)
                    self.entry_phone.insert(0, prof['phone'])
                    self.autofill_indicator.configure(
                        text=f"✨ Assigned to registered account #{b_no} ({prof['name']})",
                        text_color=COLOR_SUCCESS
                    )
            except Exception as e:
                pass

    def on_bill_no_changed(self, event):
        """Auto-populate Customer details when an existing account number (bill_no) is typed."""
        val = self.entry_bill_no.get().strip()
        if not val:
            self.autofill_indicator.configure(text="")
            return
            
        try:
            bill_no_int = int(val)
            profile = database.get_customer_by_bill_no(bill_no_int)
            if profile:
                self.entry_name.delete(0, tk.END)
                self.entry_name.insert(0, profile['name'])
                self.entry_phone.delete(0, tk.END)
                self.entry_phone.insert(0, profile['phone'])
                self.autofill_indicator.configure(
                    text=f"✨ Auto-filled profile from account #{bill_no_int} ({profile['name']})",
                    text_color=COLOR_SUCCESS
                )
                combobox_val = f"{bill_no_int} - {profile['name']}"
                # Find if this option is present in values
                vals = self.combo_select_customer.cget("values")
                match = next((v for v in vals if v.startswith(f"{bill_no_int} -")), None)
                if match:
                    self.combo_select_customer.set(match)
            else:
                self.autofill_indicator.configure(
                    text="ℹ️ New Account Number (creating new customer profile)",
                    text_color=COLOR_TEXT_MUTED
                )
                self.combo_select_customer.set("-- Select Registered Account --")
        except ValueError:
            self.autofill_indicator.configure(
                text="⚠️ Account number must be integer digits.",
                text_color=COLOR_ERROR
            )

    def validate_date(self, date_string):
        """Ensure date is in YYYY-MM-DD format."""
        try:
            datetime.strptime(date_string.strip(), "%Y-%m-%d")
            return True
        except ValueError:
            return False

    def on_base_amount_changed(self, event=None):
        base_val = self.entry_base_amount.get().strip()
        if not base_val:
            self.entry_service_charge.delete(0, tk.END)
            self.entry_total_amount.configure(state="normal")
            self.entry_total_amount.delete(0, tk.END)
            self.entry_total_amount.configure(state="disabled")
            return
            
        try:
            import math
            base_amt = int(base_val)
            if base_amt < 0:
                base_amt = 0
            # Formula: ₹10 on each ₹1000 bill
            service_charge = math.ceil(base_amt / 1000) * 10
            
            # Update service charge
            self.entry_service_charge.delete(0, tk.END)
            self.entry_service_charge.insert(0, str(service_charge))
            
            # Update total
            total = base_amt + service_charge
            self.entry_total_amount.configure(state="normal")
            self.entry_total_amount.delete(0, tk.END)
            self.entry_total_amount.insert(0, str(total))
            self.entry_total_amount.configure(state="disabled")
        except ValueError:
            pass

    def on_service_charge_changed(self, event=None):
        base_val = self.entry_base_amount.get().strip()
        service_val = self.entry_service_charge.get().strip()
        
        try:
            base_amt = int(base_val) if base_val.isdigit() else 0
            service_amt = int(service_val) if service_val.isdigit() else 0
            
            total = base_amt + service_amt
            self.entry_total_amount.configure(state="normal")
            self.entry_total_amount.delete(0, tk.END)
            self.entry_total_amount.insert(0, str(total))
            self.entry_total_amount.configure(state="disabled")
        except ValueError:
            pass

    def split_total_amount(self, total):
        """Estimate the base bill and commission from the total saved amount."""
        if total <= 0:
            return 0, 0
        service = (total // 1010) * 10
        if (total % 1010) > 0:
            service += 10
        base = total - service
        if base < 0:
            base = 0
            service = total
        return base, service

    def save_bill_form(self):
        # Read values
        bill_no = self.entry_bill_no.get().strip()
        name = self.entry_name.get().strip()
        phone = self.entry_phone.get().strip()
        start_date = self.entry_start_date.get().strip()
        due_date = self.entry_due_date.get().strip()
        base_amount = self.entry_base_amount.get().strip()
        service_charge = self.entry_service_charge.get().strip()
        total_amount = self.entry_total_amount.get().strip()
        status = self.combo_status.get()
        
        # 1. Validation
        if not all([bill_no, name, phone, start_date, due_date, base_amount]):
            messagebox.showwarning("Incomplete Fields", "Please fill in all the required fields (*).")
            return
            
        try:
            bill_no_int = int(bill_no)
            if bill_no_int <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Validation Error", "Account/Meter number must be a positive integer.")
            return
            
        if len(name) < 2:
            messagebox.showwarning("Validation Error", "Customer name must be at least 2 characters.")
            return
            
        if not phone.isdigit() or len(phone) < 8 or len(phone) > 15:
            messagebox.showwarning("Validation Error", "Phone number must contain between 8 to 15 digits.")
            return
            
        if not self.validate_date(start_date):
            messagebox.showwarning("Validation Error", "Start Date must be in YYYY-MM-DD format.")
            return
            
        if not self.validate_date(due_date):
            messagebox.showwarning("Validation Error", "Due Date must be in YYYY-MM-DD format.")
            return
            
        try:
            amount_int = int(total_amount)
            if amount_int <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Validation Error", "Total billed amount must be a positive integer.")
            return
            
        # 2. Database Action
        try:
            if self.editing_bill_id:
                # Update
                database.update_bill(
                    self.editing_bill_id, name, phone, bill_no_int, 
                    start_date, due_date, amount_int, status
                )
                messagebox.showinfo("Success", f"Bill record #{self.editing_bill_id} updated successfully!")
            else:
                # Create
                bill_id = database.add_bill(
                    name, phone, bill_no_int, 
                    start_date, due_date, amount_int, status
                )
                messagebox.showinfo("Success", f"New bill record #{bill_id} saved successfully!")
                
            # Redirect to table view
            self.show_bills_view()
        except Exception as e:
            messagebox.showerror("Database Error", f"An error occurred while saving the record: {e}")

    # ==========================================
    # VIEW: CUSTOMER DIRECTORY
    # ==========================================
    def open_register_customer_dialog(self):
        # Open modal dialog
        popup = ctk.CTkToplevel(self)
        popup.title("Register New Customer")
        popup.geometry("380x380")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        
        # Center popup
        x = self.winfo_x() + (self.winfo_width() // 2) - 190
        y = self.winfo_y() + (self.winfo_height() // 2) - 190
        popup.geometry(f"+{x}+{y}")
        
        # Theme colors
        is_dark = (ctk.get_appearance_mode() == "Dark")
        bg_color = "#1a1c23" if is_dark else "#f1f2f6"
        popup.configure(fg_color=bg_color)
        
        # Title
        ctk.CTkLabel(
            popup, text="Register Customer Account", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            text_color=COLOR_PRIMARY
        ).pack(pady=(25, 20))
        
        # Fields container
        fields_frame = ctk.CTkFrame(popup, fg_color="transparent")
        fields_frame.pack(fill="x", padx=30)
        
        # Field: Name
        ctk.CTkLabel(fields_frame, text="Customer Full Name *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).pack(anchor="w", pady=(0, 2))
        entry_name = ctk.CTkEntry(fields_frame, placeholder_text="e.g. Rahul Sharma", height=35)
        entry_name.pack(fill="x", pady=(0, 12))
        
        # Field: Phone
        ctk.CTkLabel(fields_frame, text="Phone Number *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).pack(anchor="w", pady=(0, 2))
        entry_phone = ctk.CTkEntry(fields_frame, placeholder_text="e.g. 9876543210", height=35)
        entry_phone.pack(fill="x", pady=(0, 12))
        
        # Field: Account No (bill_no)
        ctk.CTkLabel(fields_frame, text="Account/Meter Number (bill_no) *", font=ctk.CTkFont(family=FONT_FAMILY, size=12)).pack(anchor="w", pady=(0, 2))
        entry_bill_no = ctk.CTkEntry(fields_frame, placeholder_text="e.g. 5001", height=35)
        entry_bill_no.pack(fill="x", pady=(0, 12))
        
        def save_customer():
            name = entry_name.get().strip()
            phone = entry_phone.get().strip()
            bill_no = entry_bill_no.get().strip()
            
            # Simple validation
            if not all([name, phone, bill_no]):
                messagebox.showwarning("Incomplete Fields", "Please fill in all fields.", parent=popup)
                return
                
            try:
                bill_no_int = int(bill_no)
                if bill_no_int <= 0:
                    raise ValueError()
            except ValueError:
                messagebox.showwarning("Validation Error", "Account number must be a positive integer.", parent=popup)
                return
                
            if len(name) < 2:
                messagebox.showwarning("Validation Error", "Name must be at least 2 characters.", parent=popup)
                return
                
            if not phone.isdigit() or len(phone) < 8 or len(phone) > 15:
                messagebox.showwarning("Validation Error", "Phone must contain 8-15 digits.", parent=popup)
                return
                
            try:
                database.register_customer(name, phone, bill_no_int)
                messagebox.showinfo("Success", f"Customer {name} registered successfully under Account #{bill_no}!", parent=popup)
                popup.destroy()
                
                # Refresh table if we are on the customers view
                if self.current_view == "customers":
                    self.load_customers_table_data()
            except ValueError as ve:
                messagebox.showwarning("Duplicate Account", str(ve), parent=popup)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to register customer: {e}", parent=popup)
                
        # Buttons
        btns_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btns_frame.pack(fill="x", padx=30, pady=(20, 20))
        
        save_btn = ctk.CTkButton(
            btns_frame, text="Register", 
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=COLOR_SUCCESS, hover_color="#27ae60",
            command=save_customer, height=35, width=150
        )
        save_btn.pack(side="left", padx=(0, 10))
        
        cancel_btn = ctk.CTkButton(
            btns_frame, text="Cancel", 
            fg_color="#34495e", hover_color="#2c3e50",
            command=popup.destroy, height=35, width=150
        )
        cancel_btn.pack(side="left")

    def show_customers_view(self):
        self.current_view = "customers"
        self.update_sidebar_selection(self.nav_btn_customers)
        self.clear_content_container()
        
        # Main Frame
        custs_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        custs_frame.grid(row=0, column=0, sticky="nsew")
        custs_frame.grid_columnconfigure(0, weight=1)
        custs_frame.grid_rowconfigure(1, weight=1) # Table expands
        
        # 1. Header Toolbar
        toolbar_frame = ctk.CTkFrame(custs_frame, fg_color="transparent")
        toolbar_frame.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        toolbar_frame.grid_columnconfigure(0, weight=1)
        
        # Search Box
        self.cust_search_entry = ctk.CTkEntry(
            toolbar_frame, 
            placeholder_text="🔍 Search Customer Name, Phone, or Account Number...",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
            height=35
        )
        self.cust_search_entry.grid(row=0, column=0, sticky="ew")
        self.cust_search_entry.bind("<KeyRelease>", lambda e: self.load_customers_table_data())
        
        # Export Excel Button
        export_btn = ctk.CTkButton(
            toolbar_frame,
            text=" 📥 Export Excel ",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color="#107c41",
            hover_color="#0b592e",
            command=self.export_customers_to_excel,
            height=35
        )
        export_btn.grid(row=0, column=1, padx=(10, 0), sticky="e")
        
        # Register Customer Button
        register_btn = ctk.CTkButton(
            toolbar_frame,
            text=" 👤 Register Customer ",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            fg_color=COLOR_PRIMARY,
            hover_color="#185280",
            command=self.open_register_customer_dialog,
            height=35
        )
        register_btn.grid(row=0, column=2, padx=(10, 0), sticky="e")
        
        # 2. Table Card Container
        self.cust_table_card = ctk.CTkFrame(custs_frame, fg_color=COLOR_BG_CARD, corner_radius=12, border_width=1, border_color="#2d313c")
        self.cust_table_card.grid(row=1, column=0, sticky="nsew")
        self.cust_table_card.grid_columnconfigure(0, weight=1)
        self.cust_table_card.grid_rowconfigure(1, weight=1)
        
        # Table Header Row
        self.create_customer_headers(self.cust_table_card)
        
        # Scroll Frame for records
        self.cust_scroll_frame = ctk.CTkScrollableFrame(self.cust_table_card, fg_color="transparent", corner_radius=0)
        self.cust_scroll_frame.grid(row=1, column=0, sticky="nsew", padx=1, pady=(0, 5))
        self.cust_scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Load initial customer list
        self.load_customers_table_data()

    def create_customer_headers(self, parent):
        header_row = ctk.CTkFrame(parent, fg_color="#242834", height=40, corner_radius=0)
        header_row.grid(row=0, column=0, sticky="ew", padx=1, pady=1)
        header_row.grid_propagate(False)
        
        columns = [
            ("Customer Name & Phone", 0.30),
            ("Account Number (bill_no)", 0.18),
            ("Total Bills Recorded", 0.15),
            ("Total Amount Billed", 0.15),
            ("Latest Bill Due Date", 0.12),
            ("Actions", 0.10)
        ]
        
        curr_x_rel = 0.0
        for title, weight in columns:
            lbl = ctk.CTkLabel(
                header_row, 
                text=title, 
                font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
                text_color=COLOR_TEXT_MUTED,
                anchor="w" if title != "Actions" else "center"
            )
            lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w" if title != "Actions" else "center", relwidth=weight - 0.02)
            if title == "Actions":
                lbl.place(relx=curr_x_rel + weight/2, rely=0.5, anchor="center")
            curr_x_rel += weight

    def load_customers_table_data(self):
        # Clear existing rows
        for widget in self.cust_scroll_frame.winfo_children():
            widget.destroy()
            
        search_query = self.cust_search_entry.get()
        customers = database.get_unique_customers(search_query=search_query)
        
        if not customers:
            no_data_label = ctk.CTkLabel(
                self.cust_scroll_frame,
                text="No customer profiles found matching your search.",
                font=ctk.CTkFont(family=FONT_FAMILY, size=14, slant="italic"),
                text_color=COLOR_TEXT_MUTED
            )
            no_data_label.pack(pady=40)
            return

        col_w = [0.30, 0.18, 0.15, 0.15, 0.12, 0.10]
        
        for idx, cust in enumerate(customers):
            bg_row = COLOR_BG_CARD if idx % 2 == 0 else "#20232b"
            
            row_frame = ctk.CTkFrame(
                self.cust_scroll_frame, 
                fg_color=bg_row, 
                height=50, 
                corner_radius=6,
                border_width=1,
                border_color="#23262f"
            )
            row_frame.pack(fill="x", pady=3, ipady=3)
            row_frame.grid_propagate(False)
            
            curr_x_rel = 0.0
            
            # 1. Customer Name & Phone
            name_phone_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
            name_phone_frame.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[0] - 0.02)
            
            name_lbl = ctk.CTkLabel(
                name_phone_frame, 
                text=cust['name'], 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                anchor="w"
            )
            name_lbl.pack(anchor="w", fill="x")
            
            phone_lbl = ctk.CTkLabel(
                name_phone_frame, 
                text=cust['phone'], 
                font=ctk.CTkFont(family=FONT_FAMILY, size=11), 
                text_color=COLOR_TEXT_MUTED,
                anchor="w"
            )
            phone_lbl.pack(anchor="w", fill="x")
            curr_x_rel += col_w[0]
            
            # 2. Account Number (bill_no)
            acct_lbl = ctk.CTkLabel(
                row_frame, 
                text=str(cust['bill_no']), 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                anchor="w"
            )
            acct_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[1] - 0.02)
            curr_x_rel += col_w[1]
            
            # 3. Total Bills
            bills_lbl = ctk.CTkLabel(
                row_frame, 
                text=f"{cust['total_bills']} bills", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13),
                anchor="w"
            )
            bills_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[2] - 0.02)
            curr_x_rel += col_w[2]
            
            # 4. Total Amount Billed
            amt_lbl = ctk.CTkLabel(
                row_frame, 
                text=f"₹ {cust['total_amount']:,}", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
                anchor="w"
            )
            amt_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[3] - 0.02)
            curr_x_rel += col_w[3]
            
            # 5. Latest Bill Due Date
            nice_due = "N/A"
            if cust['latest_due_date']:
                try:
                    due_date_obj = datetime.strptime(cust['latest_due_date'], "%Y-%m-%d")
                    nice_due = due_date_obj.strftime("%b %d, %Y")
                except ValueError:
                    nice_due = cust['latest_due_date']
            
            latest_due_lbl = ctk.CTkLabel(
                row_frame, 
                text=nice_due, 
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                anchor="w"
            )
            latest_due_lbl.place(relx=curr_x_rel + 0.02, rely=0.5, anchor="w", relwidth=col_w[4] - 0.02)
            curr_x_rel += col_w[4]
            
            # 6. Actions Frame (Add Bill Button)
            actions_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
            actions_frame.place(relx=curr_x_rel + col_w[5]/2, rely=0.5, anchor="center")
            
            add_bill_btn = ctk.CTkButton(
                actions_frame, 
                text="➕ Bill", 
                font=ctk.CTkFont(family=FONT_FAMILY, size=11, weight="bold"),
                width=65, 
                height=26, 
                fg_color=COLOR_PRIMARY, 
                hover_color="#185280",
                command=lambda c=cust: self.show_add_edit_view(prefill_customer=c)
            )
            add_bill_btn.pack(anchor="center")

if __name__ == "__main__":
    app = ThunderBillsApp()
    app.mainloop()
