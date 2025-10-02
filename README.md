# RoleArena

The code for paper : 

**RoleArena : A Multi-Agent Role-Playing Environment for Long Multi-Turn Dialogues with Autonomous Plot Progression**

## The pipeline of RoleArena : 

![](E:/code/Fig/RoleArena_01.png)



## Get started

First you need to complete your environment using the following command: 

```bash
pip install -r requirements.txt
```

Then, you should set your own **api-key** and **api address** in /config/mapping.py

We recommend that you use [SGlang](https://github.com/sgl-project/sglang) to deploy open source models. 

Make sure you have the right key and address!



### Use RoleArena to simulate conversations

Run the following command :

```
python simulate_api_multi_en.py
```

This allows you to run simulation sessions in a multi-threaded manner.



### Dataset

**Note:** Since the released data may contain certain ethical and safety issues, we will release the complete data after a comprehensive safety review.

/data/sampled_profiles contains some role profiles.

/data/sampled_dialogues_zh contains some Chinese character dialogues

/data/sampled_dialogues_en contains some English character dialogues



### Training *PlotRole*

We provide a complete training script :

```
CUDA_VISIBLE_DEVICES=0,1,2,3,4,5,6,7 \
NNODES=3 \
NODE_RANK=$RANK \
MASTER_ADDR=$MASTER_ADDR \
MASTER_PORT=$MASTER_PORT \
NPROC_PER_NODE=8 \
swift sft \
    --model /models/Qwen2.5-72B-Instruct \
    --train_type full \
    --dataset xxx.jsonl \
    --split_dataset_ratio 0.01 \
    --torch_dtype bfloat16 \
    --num_train_epochs 1 \
    --per_device_train_batch_size 1 \
    --per_device_eval_batch_size 1 \
    --learning_rate 1e-5 \
    --gradient_accumulation_steps 16 \
    --eval_steps 100 \
    --save_steps 100 \
    --save_total_limit 2 \
    --logging_steps 5 \
    --max_length 16384 \
    --output_dir PlotRole72B \
    --system 'You are a helpful assistant.' \
    --warmup_ratio 0.05 \
    --dataloader_num_workers 8 \
    --deepspeed zero3
```

We thank [ms-swift](https://github.com/modelscope/ms-swift) for providing the training framework!



### Eval

Run the following command :

```
python eval.py
```

### 

## Case Study

### ZH

![](E:/code/Fig/case_zh_01.png)

### EN

![](E:/code/Fig/case_en_01.png)