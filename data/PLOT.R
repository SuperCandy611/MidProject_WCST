# 1. 安裝與載入必要的套件
if (!require("tidyverse")) install.packages("tidyverse")
library(tidyverse)

# 2. 讀取本機資料
# 請將 'your_data.csv' 替換成你的檔案路徑
# 如果是 Excel 檔，請改用 readxl::read_excel()
df <- read.csv("your_data.csv") 

# 3. 計算 Rule 使用的重複次數 (Trials per rule block)
# 這裡使用 data.table 的 rleid 概念，或是用 dplyr 偵測 rule 是否改變
df <- df %>%
  mutate(rule_change = if_else(rule_used != lag(rule_used, default = first(rule_used)), 1, 0),
         block_id = cumsum(rule_change)) %>%
  group_id(block_id) %>% # 這裡根據你的資料結構，確保是連續使用的計數
  mutate(trial_in_rule = row_number())

# 4. 計算平均值與標準誤差 (Standard Error)
summary_stats <- df %>%
  group_by(rule_used) %>%
  summarise(
    # Accuracy 統計
    mean_acc = mean(is_correct, na.rm = TRUE),
    se_acc = sd(is_correct, na.rm = TRUE) / sqrt(n()),
    
    # RT 統計
    mean_rt = mean(RT, na.rm = TRUE),
    se_rt = sd(RT, na.rm = TRUE) / sqrt(n()),
    
    # 每個 Rule 總共用了幾個 Trial
    total_trials = n()
  )

print("統計摘要結果：")
print(summary_stats)

# 5. 視覺化 - Accuracy (含 Error Bar)
p1 <- ggplot(summary_stats, aes(x = factor(rule_used), y = mean_acc, fill = factor(rule_used))) +
  geom_bar(stat = "identity", alpha = 0.7) +
  geom_errorbar(aes(ymin = mean_acc - se_acc, ymax = mean_acc + se_acc), width = 0.2) +
  labs(title = "Mean Accuracy by Rule Used", x = "Rule Used", y = "Accuracy (Prop. Correct)") +
  theme_minimal()

# 6. 視覺化 - Reaction Time (含 Error Bar)
p2 <- ggplot(summary_stats, aes(x = factor(rule_used), y = mean_rt, fill = factor(rule_used))) +
  geom_bar(stat = "identity", alpha = 0.7) +
  geom_errorbar(aes(ymin = mean_rt - se_rt, ymax = mean_rt + se_rt), width = 0.2) +
  labs(title = "Mean Reaction Time by Rule Used", x = "Rule Used", y = "Reaction Time (ms)") +
  theme_minimal()

# 顯示圖表
print(p1)
print(p2)