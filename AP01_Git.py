import pandas as pd
import ollama
import os
from google import genai 
from datetime import datetime

# --- [0. Security Authentication] ---
def authenticate():
    """Simple local passcode layer."""
    password = input("Enter Access Code to continue: ").strip()
    if password != "0000": # Your private passcode
        print("❌ Access Denied. System Terminated.")
        exit()
    print("✅ Identity Verified. Welcome to AISC Health Systems.")

# --- [1. Configuration & Initialization] ---
FILE_PATH = '/Users/jonathan/Desktop/xxxx folder/Health_Tracker.xlsx' #Enter your own file path
HEIGHT_IN = 72 
LOCAL_MODEL = 'qwen2.5:latest'
MY_API_KEY = "xxxxxxxx"  # Replace with your actual Gemini API Key（I chose gemini,you can choose other models）

# Global Client Initialization for Cloud Analysis
try:
    client = genai.Client(api_key=MY_API_KEY)
except Exception as e:
    print(f"⚠️ Cloud Client Init Failed: {e}")

def calculate_bmi(weight_lbs, height_in):
    """Standard BMI calculation for Imperial units."""
    if height_in <= 0: return 0
    return round((weight_lbs / (height_in ** 2)) * 703, 2)

# --- [2. Functional Logic] ---

def get_latest_status(df):
    """Displays the most recent entry from the database."""
    if df.empty:
        print("📭 Database is currently empty.")
        return
    latest = df.iloc[-1]
    print(f"\n{'='*45}")
    print(f"📊 Latest Status Snapshot ({latest['Date']}):")
    print(f"⚖️ Weight: {latest['Weight_Lbs']} lbs")
    print(f"📉 BMI: {latest.get('BMI', 'N/A')}")
    print(f"🔥 Calories: {latest.get('Calories', 0)} kcal")
    print(f"📝 Notes: {latest.get('Notes', 'N/A')}")
    print(f"{'='*45}")

def show_all_history(df):
    """View full history and perform manual corrections."""
    if df.empty:
        print("📭 No historical records found.")
        return df

    print("\n" + "📜" + "="*25 + " Full Historical Records " + "="*25)
    temp_df = df.copy()
    print(temp_df[['Date', 'Weight_Lbs', 'BMI', 'Notes']].to_string())
    print("="*65)

    modify_choice = input("\nAny data errors to correct? (y/n): ").strip().lower()
    if modify_choice == 'y':
        try:
            idx = int(input("Enter row Index to modify: "))
            if idx in df.index:
                print(f"🔧 Modifying record for date: {df.at[idx, 'Date']}")
                
                new_w = input(f"New Weight (Current: {df.at[idx, 'Weight_Lbs']} lbs): ").strip()
                if new_w:
                    w_val = float(new_w)
                    df.at[idx, 'Weight_Lbs'] = w_val
                    df.at[idx, 'BMI'] = calculate_bmi(w_val, HEIGHT_IN)
                
                new_n = input(f"New Notes (Current: '{df.at[idx, 'Notes']}'): ").strip()
                if new_n:
                    df.at[idx, 'Notes'] = new_n
                
                df.to_excel(FILE_PATH, index=False)
                print("✅ History updated and synchronized to Excel.")
            else:
                print("⚠️ Invalid Index. Modification cancelled.")
        except ValueError:
            print("❌ Input error. Ensure weight is a numerical value.")
    return df

def prepare_analysis_data(df):
    """Packages data into an engineering-style prompt for LLMs."""
    df['Date'] = pd.to_datetime(df['Date'], format='mixed', errors='coerce')
    df = df.dropna(subset=['Weight_Lbs', 'Date'])
    
    latest_row = df.iloc[-1]
    history_str = df.tail(10)[['Date', 'Weight_Lbs', 'Notes']].to_string(index=False)

    prompt = f"""
    User Profile: Jonathan. Height: 72inch. Starting weight (Aug 2025): 275lbs.
    
    [Current Entry]
    - Today's Weight: {latest_row['Weight_Lbs']}lbs
    - User Note: "{latest_row.get('Notes', 'N/A')}"
    
    [Recent Records History]
    {history_str}

    [Analysis Instructions]
    1. Progress Modeling: Analyze the weight loss slope since Aug 2025. Is it healthy?
    2. Trend Prediction: Predict weight fluctuations for the next 2-4 weeks based on behavioral notes.
    3. Visual Mapping: Use an "engineering or system-architecture analogy" to describe current state.
    4. Strategic Optimization: Provide specific advice for hydration and caloric intake.
    """
    return prompt

def run_ai_coach(choice, prompt):
    """Executes AI analysis using Local or Cloud backends."""
    if choice == '1':
        print(f"\n🤖 Invoking local environment: {LOCAL_MODEL}...")
        try:
            response = ollama.chat(model=LOCAL_MODEL, messages=[{'role': 'user', 'content': prompt}])
            print(f"\n{'🏮'*15} [Qwen Logic Analysis] {'🏮'*15}\n{response['message']['content']}")
        except Exception as e: print(f"❌ Ollama Error: {e}")
            
    elif choice == '2':
        target_model = 'gemini-2.0-flash' # Using 2.0-flash for high stability
        print(f"\n✨ Initializing Cloud Analysis ({target_model})...")
        try:
            response = client.models.generate_content(
                model=target_model,
                config={'system_instruction': "You are a calm, professional AISC Health & Performance Analyst."},
                contents=prompt
            )
            print(f"\n{'🌟'*15} [Gemini Deep Insight] {'🌟'*15}\n{response.text}")
        except Exception as e: print(f"❌ Gemini Connection Failed: {e}")

# --- [3. Main Application Entry] ---
def main():
    authenticate()
    
    if not os.path.exists(FILE_PATH):
        print(f"❌ File not found: {FILE_PATH}"); return

    df = pd.read_excel(FILE_PATH)

    while True:
        print("\n" + "🍱" + "-"*15 + " AISC Health Control Center " + "-"*15)
        print("1. View Current Weight Snapshot")
        print("2. Log Today's Data")
        print("3. Manage History (View/Edit)")
        print("4. Launch AI Coach Analysis")
        print("X. Exit Program")
        
        menu_choice = input("Select an option > ").strip().upper()

        if menu_choice == '1':
            get_latest_status(df)
        
        elif menu_choice == '2':
            try:
                weight_input = input("\nEnter Weight (lbs): ").strip()
                if weight_input:
                    weight_val = float(weight_input)
                    
                    if 150 < weight_val < 300:
                        # Mutation Detection
                        if not df.empty:
                            last_weight = df.iloc[-1]['Weight_Lbs']
                            diff = abs(weight_val - last_weight)
                            
                            if diff > 10:
                                print(f"\n🚨 [Anomaly Detected]")
                                print(f"Entry ({weight_val} lbs) differs significantly from previous record. (Diff: {round(diff, 2)} lbs).")
                                confirm = input("❓ Confirm entry as correct? (y/n): ").strip().lower()
                                if confirm != 'y':
                                    print("❌ Entry cancelled.")
                                    continue 
                        
                        cal = input("Calories Consumed (kcal): ").strip()
                        notes = input("Behavior Notes: ").strip()
                        new_entry = {
                            'Date': datetime.now().strftime('%Y-%m-%d'), 
                            'Weight_Lbs': weight_val,
                            'BMI': calculate_bmi(weight_val, HEIGHT_IN),
                            'Calories': int(cal) if cal else 0, 
                            'Notes': notes
                        }
                        df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
                        df.to_excel(FILE_PATH, index=False)
                        print(f"✅ Data successfully synchronized to Excel.")
                    else:
                        print(f"⚠️ Value {weight_val} exceeds safety thresholds.")
            except ValueError:
                print("❌ Invalid input. Use numerical values.")

        elif menu_choice == '3':
            df = show_all_history(df)

        elif menu_choice == '4':
            if df.empty:
                print("⚠️ Database empty.")
            else:
                print("\n🧠 Select Analysis Mode: [1] Local Qwen | [2] Cloud Gemini | [B] Back")
                ai_choice = input("Select > ").strip().upper()
                if ai_choice == 'B': continue
                if ai_choice in ['1', '2']:
                    prompt = prepare_analysis_data(df)
                    run_ai_coach(ai_choice, prompt)

        elif menu_choice == 'X':
            print("👋 Stay consistent, Jonathan. Farewell.")
            break
        else:
            print("⚠️ Invalid choice.")

if __name__ == "__main__":
    main()