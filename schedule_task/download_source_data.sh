#!/bin/bash
smt_prod_ip="10.128.128.177"
smt_prod_user="aauser"
LOCAL_DIR="/mnt/hdd/Repair"
# yesterday=$(date -d '1 days ago' +%Y-%m-%d)
# echo $yesterday
declare -a remote_dirs=(
    "/mnt/hdd/Repair/P3/A31SMT/DATA"
    "/mnt/hdd/Repair/P3/A31SMT/FEEDBACK"
    "/mnt/hdd/Repair/CVC/A31SMT/DATA"
    "/mnt/hdd/Repair/CD/A31SMT/DATA"
    "/mnt/hdd/Repair/CD/A31SMT/FEEDBACK"
    "/mnt/hdd/Repair/CTY/A31SMT/DATA"
    "/mnt/hdd/Repair/CTY/A31SMT/FEEDBACK"
)
for remote_dir in "${remote_dirs[@]}"; do
    local_dir="${remote_dir}"
    echo "同步 ${remote_dir} 到本地目錄 ${local_dir}"
    mkdir -p ${local_dir}  # 创建本地目录
    rsync -avz --progress --partial --timeout=60 --bwlimit=10000 ${smt_prod_user}@${smt_prod_ip}:${remote_dir}/ ${local_dir}/
done
echo "同步完成"
