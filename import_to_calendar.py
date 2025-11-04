#!/usr/bin/env python3
"""
姉崎港の高潮スケジュールを生成してCSVでGoogleカレンダーにインポートするスクリプト
"""

import requests
import json
import sys
from datetime import datetime, date, timedelta

def get_high_tide_periods(target_date, min_height=120):
    """指定日の潮位が指定値以上の時間帯を取得"""
    
    params = {
        'pc': 12, 'hc': 13,  # 千葉県姉崎港
        'yr': target_date.year, 'mn': target_date.month, 'dy': target_date.day,
        'rg': 'day'
    }
    
    try:
        response = requests.get("https://tide736.net/api/get_tide.php", params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 1:
                date_key = target_date.strftime('%Y-%m-%d')
                tide_data = data['tide']['chart'][date_key]['tide']
                
                high_periods = []
                current_period = None
                
                for tide_point in tide_data:
                    time_str = tide_point['time']
                    height = tide_point['cm']
                    
                    if time_str == "24:00":
                        time_str = "00:00"
                        tide_datetime = datetime.combine(target_date + timedelta(days=1), 
                                                       datetime.strptime(time_str, "%H:%M").time())
                    else:
                        tide_datetime = datetime.combine(target_date, 
                                                       datetime.strptime(time_str, "%H:%M").time())
                    
                    if height >= min_height:
                        if current_period is None:
                            current_period = {'start': tide_datetime, 'end': tide_datetime, 'max_height': height}
                        else:
                            current_period['end'] = tide_datetime
                            current_period['max_height'] = max(current_period['max_height'], height)
                    else:
                        if current_period is not None:
                            high_periods.append(current_period)
                            current_period = None
                
                if current_period is not None:
                    high_periods.append(current_period)
                
                return high_periods
        return []
    except Exception as e:
        print(f"データ取得エラー ({target_date}): {e}")
        return []

def generate_csv_schedule(start_date, days=7, min_height=120, csv_filename=None):
    """高潮スケジュールを生成してCSVファイルを作成"""
    
    if csv_filename is None:
        csv_filename = f"tide_schedule_{days}days.csv"
    
    events = []
    print(f"🌊 姉崎港 出船/入船可スケジュール生成中")
    print(f"📊 期間: {start_date} から {days}日間, 最低潮位: {min_height}cm")
    print("=" * 50)
    
    for day_offset in range(days):
        target_date = start_date + timedelta(days=day_offset)
        periods = get_high_tide_periods(target_date, min_height)
        
        print(f"📅 {target_date.strftime('%m/%d (%a)')}: ", end="")
        
        if periods:
            print(f"{len(periods)}個の出船/入船可期間")
            for period in periods:
                start_time = period['start']
                end_time = period['end']
                max_height = period['max_height']
                
                events.append({
                    'start': start_time,
                    'end': end_time,
                    'max_height': max_height
                })
                print(f"    🚢 {start_time.strftime('%H:%M')}-{end_time.strftime('%H:%M')} (最高: {max_height:.0f}cm)")
        else:
            print("出船/入船可期間なし")
    
    if not events:
        print("\n❌ 出船/入船可期間がありません")
        return False
    
    # CSVファイルを作成
    csv_content = "Subject,Start Date,Start Time,End Date,End Time,Description,Location\n"
    
    for event in events:
        start_dt = event['start']
        end_dt = event['end']
        max_height = event['max_height']
        
        subject = "出船/入船可"
        start_date_str = start_dt.strftime('%m/%d/%Y')
        start_time_str = start_dt.strftime('%H:%M')
        end_date_str = end_dt.strftime('%m/%d/%Y')
        end_time_str = end_dt.strftime('%H:%M')
        description = f"姉崎港 高潮期間 最高潮位: {max_height:.1f}cm 期間: {start_time_str} - {end_time_str}"
        location = "姉崎港"
        
        csv_line = f'"{subject}",{start_date_str},{start_time_str},{end_date_str},{end_time_str},"{description}","{location}"\n'
        csv_content += csv_line
    
    # CSVファイルに保存
    with open(csv_filename, 'w', encoding='utf-8') as f:
        f.write(csv_content)
    
    print(f"\n✅ CSVファイルを作成しました: {csv_filename}")
    print(f"📊 {len(events)}個のイベントを生成しました")
    
    # インポート手順を表示
    print_import_instructions(csv_filename)
    
    return True

def print_import_instructions(csv_filename):
    """Googleカレンダーインポート手順を表示"""
    print(f"""
📅 Googleカレンダーインポート手順:

1. Googleカレンダーを開く: https://calendar.google.com/

2. 左側メニュー「他のカレンダー」の「+」をクリック

3. 「インポート」を選択

4. 「ファイルを選択」で {csv_filename} を選択

5. インポート先カレンダーを選択:
   d49be6b65cf77fd1499456f0e94d190288aa8a6a7dea4642d7bbddcabd3632eb@group.calendar.google.com

6. 「インポート」をクリック

🎉 完了！出船/入船可の予定がカレンダーに登録されます。
""")

def main():
    """メイン関数"""
    
    print("🚢 姉崎港 出船/入船可スケジュール → CSV生成ツール")
    print("=" * 60)
    
    # デフォルト設定
    start_date = date.today()
    days = 7
    min_height = 120
    csv_filename = None
    
    # コマンドライン引数の処理
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help":
            print("使用方法:")
            print("  python import_to_calendar.py [日数] [最低潮位cm] [CSVファイル名]")
            print("  例: python import_to_calendar.py")
            print("  例: python import_to_calendar.py 14")
            print("  例: python import_to_calendar.py 14 130")
            print("  例: python import_to_calendar.py 14 130 my_schedule.csv")
            return
        
        try:
            if len(sys.argv) > 1: days = int(sys.argv[1])
            if len(sys.argv) > 2: min_height = int(sys.argv[2])
            if len(sys.argv) > 3: csv_filename = sys.argv[3]
        except ValueError:
            print("❌ 数値を正しく入力してください")
            return
    
    # スケジュール生成
    success = generate_csv_schedule(start_date, days, min_height, csv_filename)
    
    if not success:
        print("スケジュール生成に失敗しました")

if __name__ == "__main__":
    main()