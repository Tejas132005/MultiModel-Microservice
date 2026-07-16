import os
import glob

def fix_configs():
    base_dir = r"c:\Users\Laptop\OneDrive\Desktop\KPMG\multimodal_prototype"
    config_files = glob.glob(os.path.join(base_dir, "*_service", "config.py"))
    
    for file_path in config_files:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # We want to replace the class Config: block with a model_config
        new_lines = []
        in_config = False
        has_settings_dict = False
        
        for line in lines:
            if "from pydantic_settings import BaseSettings" in line:
                new_lines.append(line.rstrip() + ", SettingsConfigDict\n")
            elif "class Config:" in line:
                in_config = True
                new_lines.append("    model_config = SettingsConfigDict(\n")
                new_lines.append("        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'),\n")
                new_lines.append("        extra='ignore'\n")
                new_lines.append("    )\n")
            elif in_config:
                if line.strip() == "" or line.startswith("    ") or line.startswith("\t"):
                    continue
                else:
                    in_config = False
                    new_lines.append(line)
            else:
                new_lines.append(line)
                
        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
        print(f"Fixed {file_path}")

if __name__ == "__main__":
    fix_configs()
