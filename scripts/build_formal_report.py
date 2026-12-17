"""Build the formal Chinese report from the completed experiment evidence."""
from pathlib import Path
import re

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / 'results/formal_report/figures'
FIG.mkdir(parents=True, exist_ok=True)
font = font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
font_manager.fontManager.addfont(font.get_file())
plt.rcParams.update({'font.sans-serif': [font.get_name()], 'axes.unicode_minus': False,
                     'font.size': 12})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / f'{name}.png', dpi=220, bbox_inches='tight')
    fig.savefig(FIG / f'{name}.svg', bbox_inches='tight')
    plt.close(fig)


def figures():
    depth = pd.read_csv(BASE / 'results/wdbc/A3_tree_depth/metrics.csv')
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, metric, label in zip(axes, ['accuracy', 'balanced_accuracy'], ['准确率', '平衡准确率']):
        for split, text in [('train', '训练集'), ('validation', '验证集')]:
            ax.plot(range(5), depth[depth.split == split][metric], 'o-', label=text)
        ax.set_xticks(range(5), ['一', '二', '三', '四', '不限'])
        ax.set_xlabel('最大深度')
        ax.set_title(label)
        ax.set_ylim(.88, 1.015)
        ax.grid(alpha=.2)
        ax.legend()
    save(fig, '深度比较')
    table = pd.read_csv(BASE / 'results/wdbc/D_model_comparison/metrics.csv')
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    names = ['单树', '全特征装袋集成', '随机森林']
    axes[0].bar(names, table.prediction_sd_mean, color=['#73828c', '#167d9a', '#d26935'])
    axes[0].set_title('逐记录预测概率标准差的平均值')
    axes[0].set_ylabel('概率标准差')
    axes[1].bar(names, table.class_flip_rate * 100, color=['#73828c', '#167d9a', '#d26935'])
    axes[1].set_title('三十次重拟合中曾改变类别的记录')
    axes[1].set_ylabel('占验证记录的比例（%）')
    axes[1].set_ylim(0, 30)
    for ax in axes:
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
    save(fig, '训练扰动稳定性')
    table = pd.read_csv(BASE / 'results/wdbc/D_tree_count/tree_count_curve.csv')
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for model, name in [('bagging', '全特征装袋集成'), ('random_forest', '随机森林')]:
        part = table[table.model == model]
        ax.plot(range(5), part.validation_roc_auc, 'o-', label=name)
    ax.set_xticks(range(5), ['1', '10', '50', '100', '300'])
    ax.set_xlabel('树的数量（按设置等距排列）')
    ax.set_ylabel('验证集曲线下面积')
    ax.set_ylim(.92, 1.005)
    ax.legend()
    ax.grid(alpha=.2)
    save(fig, '树数比较')
    table = pd.read_csv(BASE / 'results/wdbc/F_fair_comparison/model_comparison.csv')
    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.errorbar(range(4), table.cv_auc_mean, yerr=table.cv_auc_sd, fmt='o', capsize=6, color='#167d9a')
    ax.set_xticks(range(4), ['逻辑回归', '径向基核支持向量机', '随机森林', '梯度提升'])
    ax.set_ylabel('五折曲线下面积均值及标准差')
    ax.set_ylim(.97, 1.01)
    ax.grid(axis='y', alpha=.2)
    save(fig, '公平比较')


TEXT = r'''集成学习与 Bootstrapping 实验报告

一、引言
## 1.1 研究背景与目标
### 1.1.1 研究问题
本实验依据《第 10 讲工作单》及配套课件，研究多个模型的组合如何影响分类表现与训练样本扰动下的预测稳定性。实验依次分析决策树、投票、Bootstrap、Bagging、随机森林及 Boosting，并在同一评价协议下比较逻辑回归、径向基核支持向量机、随机森林和梯度提升。
### 1.1.2 实验思路
通过控制树深、重抽样、树数和学习率，区分训练拟合、验证表现和预测波动。运行前预测与实测观察分别记录。结果解释同时考虑数据划分、评价指标、解释成本及证据适用范围，最终形成模型候选与研究备忘录。

二、数据与方法
## 2.1 数据来源与质量核查
### 2.1.1 数据方案与记录含义
课程提供 WDBC 与 CTG 两套互选方案。教师未指定方案，本实验采用 WDBC，输入以当前文件夹的学生工作单及 data/student 为准。根据课程数据说明，每行对应乳腺肿块细针穿刺图像提取的细胞核特征记录，共有 30 个连续特征。课程将标签重编码为 malignant=1 表示恶性、0 表示良性。sample_id 用于追踪记录，建模时剔除。[1–3]
标签描述本数据中的诊断类别。模型给出的恶性概率用于当前分类任务，其解释受训练数据与模型校准程度影响。患者未来患病风险需要相应随访数据和独立验证。
### 2.1.2 固定划分与质量检查
训练集包含 341 条记录，其中良性 214 条、恶性 127 条。验证集包含 114 条记录，其中良性 71 条、恶性 43 条。两者合并为 455 条开发记录，另有 114 条锁定测试记录。
训练与验证表均无缺失值，各表 sample_id 唯一，两集合编号交集为零，各表特征完全重复的记录数为零。数值均为有限值。数据缺少可核验患者独立性的分组字段，因此后续按行分层或重抽样的结果受此限制。
## 2.2 评价协议与指标
### 2.2.1 拟合、验证与交叉验证
固定划分实验在 341 条训练记录上拟合，在相同 114 条验证记录上评价。模型参数复用课程设置，随机种子为 1010。逻辑回归和支持向量机采用包含 StandardScaler 的流水线，标准化参数仅由对应训练数据拟合。
公平比较另在 455 条开发记录上进行五折分层交叉验证，shuffle=True、random_state=1010，各模型共用折划分。标准化在训练折内完成。交叉验证标准差采用样本标准差，ddof=1。验证集已参与前期教学比较，开发集交叉验证的结果属于内部评价。锁定测试集评价及外部医院评价均未开展。
### 2.2.2 评价指标定义
以恶性为正类，TP 为正确判为恶性的数量，FN 为恶性漏判数量，TN 为正确判为良性的数量，FP 为良性误判数量。准确率为 (TP+TN)/N。平衡准确率为两类召回率的均值，公式为 BA=[TP/(TP+FN)+TN/(TN+FP)]/2。
ROC-AUC 衡量恶性记录得分高于良性记录得分的排序能力，并列计半分。对支持向量机采用 decision_function 得分，其余相应模型采用恶性预测概率。分类指标使用模型 predict 的输出，保留默认判别及概率并列处理规则。对数损失为 −平均值[y ln(p)+(1−y)ln(1−p)]，数值越低表示概率预测与标签越一致。
## 2.3 模型设置与稳定性设计
### 2.3.1 主要模型配置
深度实验使用 Gini 决策树，最大深度为 1、2、3、4、不限。三模型比较使用深度为 4 的单树、100 棵不限深度全特征 Bagging，以及 100 棵每节点按特征数平方根抽取候选特征的随机森林。全特征 Bagging 的各树在分裂时可使用全部特征，随机森林通过节点候选特征随机化增加树之间的差异。
Boosting 曲线实验采用 GradientBoostingClassifier，基树深度为 3，学习率为 0.03、0.1、0.3，各训练 300 轮。公平比较采用课程预设逻辑回归、C=1 的 RBF-SVM、100 棵随机森林，以及学习率 0.1、100 轮、深度 3 的梯度提升。逻辑回归 max_iter=5000，其余完整参数见各实验 run_info.json。
### 2.3.2 共同训练扰动与统计口径
三种树模型共用 30 份外层 Bootstrap 训练集，每份从原训练集有放回抽取 341 次。每次外层重抽样后，单树拟合一棵树，Bagging 与随机森林各拟合包含 100 棵树的完整集成，后两者保留内部重抽样机制。各模型随机种子固定，在相同 114 条验证记录上预测。
对每条固定验证记录，先计算 30 次重拟合预测概率的总体标准差，ddof=0，再对 114 条记录取平均。类别翻转率定义为 30 次重拟合中至少出现过两种预测类别的记录数除以 114。两项统计描述训练样本组成改变时预测的波动，真实标签用于评价正确性，预测波动本身可直接由多次预测计算。

三、实验结果
## 3.1 决策树的切分与深度（活动 A）
### 3.1.1 示例树与 Gini 手算
课件示例中，最差周长为 120 的样本超过根节点阈值 105.95，沿“否”分支进入右节点。平均凹点数 0.08 超过阈值 0.05，再沿“否”分支进入叶节点四。叶内良性 3 条、恶性 112 条，恶性概率为 112/(3+112)=0.973913，约为 97.39%。该值由课件叶节点计数手算得到。[1]
二分类节点的 Gini 不纯度为 G=1−p²−(1−p)²。父节点含 10 条良性、10 条恶性，G=0.5。方案甲将其切分为 9/1 和 1/9，两侧 Gini 均为 0.18，加权后为 0.18，不纯度下降 0.32。方案乙两侧均为 5/5，加权 Gini 为 0.5，下降为零，因此选择甲。树在候选特征与阈值中寻找加权不纯度下降较大的切分。
### 3.1.2 深度实验的预测与结果
运行前原始预测为“我觉得训练集和验证集的分类表现会更好”。在概念讨论后、运行前进一步判断，训练集分得更纯时，验证表现可能改善，具体效果仍需验证。
| 最大深度 | 训练准确率 | 验证准确率 | 验证平衡准确率 | 验证 ROC-AUC |
|---|---:|---:|---:|---:|
| 1 | 0.9326 | 0.9123 | 0.9158 | 0.9158 |
| 2 | 0.9560 | 0.9561 | 0.9510 | 0.9718 |
| 3 | 0.9795 | 0.9737 | 0.9743 | 0.9735 |
| 4 | 0.9883 | 0.9649 | 0.9627 | 0.9528 |
| 不限（实际深度 7） | 1.0000 | 0.9649 | 0.9672 | 0.9672 |
![图 1 决策树深度与训练、验证表现。纵轴从 0.88 起，观察细微差异时应结合数值表。](results/formal_report/figures/深度比较.png)
训练准确率随树深增加持续上升，不限深度时达到 100%。验证准确率在深度 3 时最高，为 111/114，深度 4 与不限深度时均为 110/114。原始预测中训练表现改善的部分得到支持，验证表现持续改善的部分与实测不符。新增切分能够拟合训练集的局部细节，也可能增加过拟合倾向。深度 3 与深度 4 的验证准确率仅相差一条记录，结论受当前划分影响。
### 3.1.3 重抽样浅树与尺度变化
运行前预测认为，不同 Bootstrap 训练集会使根节点特征和阈值发生变化。固定深度为 2，对五份重抽样训练集拟合后得到下表。
| 训练数据 | 不同记录数 | 根节点特征 | 阈值 |
|---|---:|---|---:|
| 原训练集 | 341 | 最差周长 | 105.950 |
| 重抽样 1 | 219 | 最差周长 | 113.150 |
| 重抽样 2 | 212 | 最差半径 | 16.795 |
| 重抽样 3 | 210 | 最差周长 | 105.950 |
| 重抽样 4 | 225 | 最差周长 | 105.950 |
| 重抽样 5 | 208 | 最差周长 | 113.750 |
五次结果涉及两种根节点特征和四种特征—阈值组合，说明训练扰动可能改变切分。第三、第四次根节点相同，后续节点仍有差异。因此，数据改变可能影响结构，根节点相同也允许后续结构不同。
对单特征作正比例缩放，并同步缩放切分阈值，记录排序与左右分组保持一致，Gini 计算也保持一致。这解释了树通常无需标准化。逻辑回归的正则化和 RBF-SVM 的距离计算受尺度影响，本实验对这两类模型采用训练数据拟合的标准化。
## 3.2 投票与平均预测方差（活动 B）
### 3.2.1 样本 B 的硬投票与软投票
工作单样本 B 的真值为 0，三棵树预测类别为 0、1、1，预测恶性概率分别为 0.20、0.60、0.65。硬投票得到 1，预测错误。软投票的平均概率为 (0.20+0.60+0.65)/3=0.4833，按 0.5 阈值预测为 0，与真值相符。本例反映汇总概率能够利用各模型判断强弱的信息，实际效果仍取决于模型概率质量。
### 3.2.2 方差公式与相关性含义
在固定输入 x 处，设模型预测 f₁(x),…,f_B(x) 随训练样本和训练随机性变化，预测方差均为 σ²，任意两个不同模型的预测相关系数均为 ρ，则平均预测的方差为
Var(f̄)=B⁻²[Bσ²+B(B−1)ρσ²]=ρσ²+(1−ρ)σ²/B。
B 个方差项来自各模型自身，B(B−1) 个有序协方差项来自所有 i≠j 的模型对。对于 i<j 的无序模型对，有 B(B−1)/2 对，方差展开中各出现两次。相关系数定义为 Cov(f_i,f_j)/(SD(f_i)SD(f_j))。可在固定 x 处重复整个训练过程，成对收集预测后计算相关系数。
独立时 ρ=0，公式化为 σ²/B。在可随树数扩展的非负等相关假设下，树数增大使第二项减小，极限为 ρσ²。若各树经常共同犯错，平均的收益受限。等方差和等相关是假设性的简化，主要用于解释机制。Bagging 特别适合对训练扰动敏感的深树，主要降低预测方差。
## 3.3 Bootstrap、Bagging 与袋外评价（活动 C）
### 3.3.1 有放回抽样与理论比例
对 [1,2,3,4,5] 有放回抽取五次的一轮结果为 [1,1,2,4,4]，其中 1 与 4 重复，3 与 5 为该轮袋外样本。一般从 n 条记录抽取 n 次时，某条记录未被抽中的概率为 (1−1/n)^n，至少出现一次的概率为 1−(1−1/n)^n。n=5 时分别为 32.768% 和 67.232%，n 增大时袋外比例期望接近 e⁻¹。
### 3.3.2 一千轮模拟结果
运行前预测为每轮比例随机变化。使用随机种子 1010 模拟 1,000 轮，每轮从五个索引抽取五次。不同索引占比均值为 67.500%，袋外占比均值为 32.500%，分别与理论期望相差 +0.268 和 −0.268 个百分点。不同索引数为 1、2、3、4、5 的轮数依次为 2、97、464、398、39。枚举全部 3,125 个等概率抽样序列，独立核验不同索引占比期望为 67.232%。
![图 2 五个索引的一千轮 Bootstrap 模拟。单轮结果随机，累计平均值逐渐接近理论期望。](results/C2_bootstrap_simulation/simulation.png)
单轮不同索引占比只能取 20%、40%、60%、80%、100%。累计平均值逐渐稳定描述多轮平均规律，各轮仍然保留随机性。
### 3.3.3 并行训练与袋外预测
Bagging 对同一原训练集分别有放回抽样，各份样本训练一棵树，最终平均预测概率。各树训练无需前一棵树的错误信息，因此可以并行。训练样本有重叠，各树预测可能相关。
对某条训练记录计算 OOB 预测时，仅汇总训练中未抽到该记录的树。教学示例的记录 3 真实标签为 1，符合条件的树 1 和树 3 分别输出 0.80、0.40，平均为 0.60，得到正确类别 1。对各条记录形成 OOB 汇总预测后，可按记录计算错误率。
OOB 评价可支持内部模型比较与参数选择。若反复比较许多设置并选择最高 OOB 分数，选择过程也会迎合该评价结果。最终独立评价需要按课程安排使用锁定测试集。该记录在其他树中参与训练符合 Bagging 机制，其自身 OOB 汇总通过筛选树保持相应的训练排除关系。
## 3.4 单树、Bagging 与随机森林（活动 D）
### 3.4.1 表现与训练扰动稳定性
运行前判断 Bagging 对训练样本扰动更稳定，同时认为随机森林的验证表现未必更高。固定划分评价与三十次重拟合结果如下。
| 模型 | 验证 ROC-AUC | 平衡准确率 | 平均概率标准差 | 类别翻转率 |
|---|---:|---:|---:|---:|
| 单树，深度 4 | 0.9528 | 0.9627 | 0.0855 | 24.56%（28/114） |
| 全特征 Bagging，100 棵 | 0.9984 | 0.9813 | 0.0415 | 15.79%（18/114） |
| 随机森林，100 棵 | 0.9971 | 0.9581 | 0.0284 | 7.02%（8/114） |
![图 3 三种树模型在共同三十份重抽样训练集上的预测波动。各次均在相同验证记录上预测。](results/formal_report/figures/训练扰动稳定性.png)
Bagging 的平均概率标准差与类别翻转率均低于单树，随机森林进一步下降，支持集成平均及候选特征随机化缓解训练扰动敏感性的解释。节点只看到部分候选特征时，一些树可能错过当前最优特征，单树预测能力可能下降，多树间的相关性也可能减小，两种效应共同影响最终表现。当前随机森林更稳定，Bagging 的固定验证表现更高，选型需要同时考虑两项证据。
### 3.4.2 树数增加的收益
原始预测为验证表现先提高、再趋于稳定。分别将树数设为 1、10、50、100、300，得到下表。
| 树数 | Bagging 验证 ROC-AUC | 随机森林验证 ROC-AUC |
|---|---:|---:|
| 1 | 0.9274 | 0.9369 |
| 10 | 0.9975 | 0.9966 |
| 50 | 0.9987 | 0.9972 |
| 100 | 0.9984 | 0.9971 |
| 300 | 0.9980 | 0.9969 |
![图 4 树数与验证表现。纵轴从 0.92 起，树数按设置等距排列。](results/formal_report/figures/树数比较.png)
从 1 棵增至 10 棵的提升较大，50 棵后变化很小，并出现轻微回落。增加树数通常使平均预测更稳定，验证分数仍可波动。此次结果可描述为早期收益明显、随后趋稳。Bagging 与随机森林在 300 棵时的袋外准确率分别为 0.9472、0.9619，此项指标与表中验证 ROC-AUC 的定义不同。
### 3.4.3 特征重要性与相关信息
使用 300 棵随机森林，比较不纯度重要性与固定验证集上的置换重要性。后者独立打乱某个特征 20 次，记录 ROC-AUC 下降均值及标准差，打乱时沿用已拟合模型。
| 特征 | 不纯度重要性 | 置换后 ROC-AUC 下降均值 | 打乱标准差 |
|---|---:|---:|---:|
| 最差周长 | 0.13480 | 0.000197 | 0.001342 |
| 最差面积 | 0.13199 | 0.001384 | 0.001650 |
| 最差半径 | 0.11959 | 0.000074 | 0.000875 |
| 最差凹点数 | 0.11768 | 0.002547 | 0.001502 |
| 平均凹点数 | 0.06880 | 0.001056 | 0.000774 |
![图 5 两种特征重要性与训练集特征相关性。误差条表示二十次打乱的标准差。](results/wdbc/D_feature_importance/importance_comparison.png)
两种排序部分一致。不纯度重要性前列为最差周长、最差面积、最差半径，置换重要性前列为最差凹点数、最差纹理、最差面积。训练集中，最差周长与最差半径相关系数为 0.9938，最差周长与最差面积为 0.9774，最差半径与最差面积为 0.9827。
高度相关特征可提供相互替代的信息，打乱单一特征后，模型仍可利用其他相关特征。因此单特征置换下降小，可与较高不纯度重要性并存。两种重要性衡量模型使用信息的不同方面，其数值受评价数据、相关结构和模型设置影响。因果效应需要相应设计和识别假设。
## 3.5 Boosting 的顺序依赖（活动 E）
### 3.5.1 AdaBoost 与梯度提升机制
AdaBoost 提高前轮错分记录的相对权重，使下一轮更关注难以分类的记录。新一轮权重依赖前轮预测，各轮存在顺序依赖。持续关注错误标签可能迎合标签噪声。此部分按工作单进行概念分析。
二分类对数损失在原始得分 F 处的负梯度为 y−p，其中 p=sigmoid(F)。梯度提升让新回归树拟合该修正方向，结合叶节点更新及学习率加入当前原始得分，再通过 sigmoid 得到概率。例如 y=1、p=0.95 时，负梯度为 0.05，修正需求小于 p=0.70 时的 0.30。学习率控制每轮更新幅度。
### 3.5.2 学习率和轮数实验
运行前预测学习率 0.3 下降更快，验证损失先下降、后趋于稳定。三个学习率各训练 300 轮，固定其他设置，记录逐轮训练及验证对数损失。
| 学习率 | 第 10 轮训练损失 | 第 300 轮训练损失 | 验证损失最低轮次 | 最低验证损失 | 第 300 轮验证损失 |
|---|---:|---:|---:|---:|---:|
| 0.03 | 0.448504 | 0.001806 | 300 | 0.066771 | 0.066771 |
| 0.10 | 0.208555 | 0.00000178 | 75 | 0.073667 | 0.121101 |
| 0.30 | 0.045899 | 0.00000000567 | 36 | 0.078088 | 0.158839 |
![图 6 三个学习率的梯度提升损失曲线。上排展示全景，下排展示对应低损失局部，同列属于同一模型。](results/wdbc/E3_boosting_curves/learning_curves.png)
学习率 0.3 的训练损失在早期下降最快。学习率 0.1 与 0.3 的验证损失分别在 75、36 轮达到最低，此后整体回升，体现过拟合倾向。学习率 0.03 在考察的 300 轮内于最后一轮最低，最优轮次的判断限于已检查范围。
学习率 0.1 时，应依据验证损失选择第 75 轮。训练损失持续下降同时伴随验证损失回升时，继续叠加树可能降低泛化表现。采用早停可以实现按验证表现保留较优轮次的原则。本活动的选轮观察单独报告，后续公平比较沿用课程预设的 100 轮基线。
### 3.5.3 XGBoost、LightGBM 与 sklearn 实现
三者均包含梯度提升树方法。XGBoost 的树提升目标加入复杂度正则项，并利用损失的一阶、二阶导数构造更新。正则化强度与数据共同影响结果，轮数仍需结合验证表现控制。[4]
LightGBM 采用直方图方法，将连续特征值分箱以提高训练效率，并按损失下降最大的叶节点进行优先生长。小样本下仍需通过叶节点数、深度等参数控制复杂度。[5]
本实验实际运行 sklearn 的 GradientBoostingClassifier。sklearn 另提供 HistGradientBoostingClassifier，采用直方图方法并支持缺失值处理等功能。[6] XGBoost 与 LightGBM 在本实验中仅查阅官方资料，报告中的实测曲线来自上述 sklearn 模型。
## 3.6 公平比较与模型候选（活动 F）
### 3.6.1 原始判断与统一协议结果
运行前判断集成模型未必胜过简单基线。四种模型的验证结果及开发集五折 ROC-AUC 如下，折间标准差描述同一划分方案下各折结果的离散程度。
| 模型 | 验证 ROC-AUC | 验证平衡准确率 | 五折 ROC-AUC 均值±标准差 |
|---|---:|---:|---:|
| 逻辑回归 | 1.0000 | 0.9930 | 0.9942±0.0099 |
| 径向基核支持向量机 | 1.0000 | 1.0000 | 0.9928±0.0096 |
| 随机森林 | 0.9971 | 0.9581 | 0.9893±0.0100 |
| 梯度提升 | 0.9967 | 0.9581 | 0.9883±0.0125 |
![图 7 开发集五折 ROC-AUC 的均值及标准差。误差条表示折间标准差。](results/formal_report/figures/公平比较.png)
当前预设参数下，逻辑回归和支持向量机的验证表现及五折均值均高于两种集成基线。逻辑回归与其他三者五折均值差约为 0.0014、0.0049、0.0059，小于各模型约 0.0096 至 0.0125 的折间标准差。该量级比较仅作描述，统计显著性需要另外的推断设计。
### 3.6.2 混淆计数与解释成本
| 模型 | 正确良性 TN | 良性误报 FP | 恶性漏判 FN | 正确恶性 TP |
|---|---:|---:|---:|---:|
| 逻辑回归 | 70 | 1 | 0 | 43 |
| 径向基核支持向量机 | 71 | 0 | 0 | 43 |
| 随机森林 | 70 | 1 | 3 | 40 |
| 梯度提升 | 70 | 1 | 3 | 40 |
逻辑回归与支持向量机 ROC-AUC 均为 1，说明本次验证集正负记录排序完全分开。逻辑回归默认分类规则仍产生一条误报，说明排序指标与固定判别规则评价不同方面。单次验证满分的解释受样本量及划分影响，五折结果提供了额外内部证据。
逻辑回归可借助标准化后系数说明条件关联，解释时仍需考虑相关特征。支持向量机采用非线性边界，整体解释成本较高。树集成可以辅以特征重要性及局部分析，但多树共同规则的完整说明更复杂。结合现有表现及解释成本，保留逻辑回归与支持向量机两个候选。
## 3.7 稳定性与不确定性的证据范围（活动 G）
### 3.7.1 训练扰动、指标抽样和外部人群
三十次重拟合说明，在本次按行 Bootstrap 方案下，随机森林对训练样本组成变化的预测波动小于单树和 Bagging。逻辑回归与支持向量机尚未参与这一稳定性实验，当前选型需保留该证据缺口。
固定已拟合模型后，对评价记录及其标签、预测一起重抽样，可以研究评价指标的抽样波动并计算 Bootstrap 区间。本实验未计算该类区间。跨医院人群的设备、采集过程和样本构成可能变化，外部表现需要对应人群数据评价。当前证据范围为课程数据上的内部评价，患者独立性也受缺少分组字段的限制。
## 3.8 方法对照与研究备忘录（活动 H）
### 3.8.1 Bagging 与 Boosting 对照
| 方面 | Bagging（含随机森林） | Boosting |
|---|---|---|
| 训练方式 | 基学习器可并行训练 | 各轮依次训练，依赖当前预测 |
| 数据或权重 | 分别有放回重抽样，随机森林还随机抽取节点候选特征 | AdaBoost 更新样本权重，梯度提升计算损失负梯度 |
| 常见基学习器 | 较深的树，通过平均缓解扰动敏感性 | 较浅的树，AdaBoost 常用树桩 |
| 主要作用 | 降低预测方差 | 降低系统性偏差，实际偏差和方差受设置影响 |
| 噪声与轮数 | 平均可缓解部分波动，树数收益逐渐减小，仍受噪声影响 | 持续修正可能迎合噪声，需联合控制学习率和轮数 |
| 关键超参数 | 树数、深度、叶节点样本数、抽样比例、候选特征数 | 学习率、轮数、基树深度、叶节点约束及实现中的正则化参数 |
### 3.8.2 研究备忘录
在当前 WDBC 数据和固定评价协议下，我保留逻辑回归与径向基核支持向量机作为候选。两者验证 ROC-AUC 均为 1，平衡准确率分别为 0.9930 和 1.0000。开发集五折 ROC-AUC 为 0.9942±0.0099 和 0.9928±0.0096，均值差小于折间波动的量级。稳定性实验显示，随机森林比单树和 Bagging 的预测波动更小，但该实验尚未覆盖两个候选，需保留这一证据缺口。解释成本上，逻辑回归较便于说明系数关联，支持向量机的非线性边界解释较复杂。当前结论限于本数据内部评价，患者独立性无法核验。如果后续在另一家医院按预先确定的方案评价，支持向量机持续漏判更少的恶性样本，且误报可接受，我会更倾向于选择它。特征重要性仅用于说明模型依赖的信息，外部证据仍需结合目标人群与应用要求解释。

四、讨论与结论
## 4.1 实验发现与适用范围
### 4.1.1 集成机制与性能差异
决策树加深提高了训练拟合程度，验证表现呈非单调变化。重抽样浅树的根节点及后续结构发生变化，体现单树对样本组成的敏感性。Bagging 汇总多棵树，随机森林进一步加入候选特征随机化，两者均降低了本次训练扰动下的预测波动。梯度提升通过顺序修正降低训练损失，学习率与轮数共同影响验证曲线。
### 4.1.2 模型候选与结论限制
在当前固定参数和内部评价中，逻辑回归与径向基核支持向量机表现较好，保留两者符合已有证据。树数增加、正则化和单次验证满分均需要结合具体曲线、样本及评价协议解释。验证集的多轮使用、患者独立性信息缺失、候选模型稳定性尚未比较，以及独立测试和外部评价尚未开展，共同界定了本报告结论的适用范围。

五、复现附录
## 5.1 环境与运行入口
### 5.1.1 软件环境
实验环境为 Windows，Python 3.12.15，NumPy 2.3.5，pandas 2.3.3，scikit-learn 1.8.0，Matplotlib 3.10.8。实际解释器为 D:/anaconda/envs/highdim/python.exe。所有脚本按自身位置解析项目路径，运行目录变化时仍可找到学生数据。随机种子统一为 1010，各实验完整参数和输入摘要保存在对应 run_info.json。
### 5.1.2 复现脚本与输出
在项目目录中，使用上述解释器依次执行下表脚本可复现实验。以 PowerShell 为例，可运行 & 'D:\anaconda\envs\highdim\python.exe' scripts/tutor_tree_depth.py，其他脚本替换末尾路径。正式稿构建脚本读取已完成实验的结果表，生成报告正文、Word 和配套中文图。
| 内容 | scripts 下的脚本 | results 下的结果目录 |
|---|---|---|
| 决策树深度 | tutor_tree_depth.py | wdbc/A3_tree_depth |
| 重抽样浅树 | tutor_tree_bootstrap.py | wdbc/A4_bootstrap_trees |
| 千轮模拟 | tutor_bootstrap_simulation.py | C2_bootstrap_simulation |
| 三模型及稳定性 | tutor_ensemble_comparison.py | wdbc/D_model_comparison |
| 树数曲线 | tutor_tree_count.py | wdbc/D_tree_count |
| 特征重要性 | tutor_feature_importance.py | wdbc/D_feature_importance |
| 提升学习曲线 | tutor_boosting_learning_curve.py | wdbc/E3_boosting_curves |
| 公平比较 | tutor_fair_comparison.py | wdbc/F_fair_comparison |
| 正式报告构建 | build_formal_report.py | formal_report/figures |
## 5.2 输入摘要与独立核验
### 5.2.1 数据文件 SHA256
训练集 train.csv 的 SHA256 为 37214ac7e40fcbe336e3f8d0b3567bd979d22ed7d734ce592b3d171ce05608b7。
验证集 validation.csv 的 SHA256 为 8df3d9aa50c9ab55b18ab9f2f0d87e17c12c4d1c4b8a53126644a25f2d9d809f。
### 5.2.2 数值一致性核验
准确率和平衡准确率通过混淆计数公式独立核对。公平比较的 ROC-AUC 通过正负记录两两排序、并列半分的显式计算核对。稳定性标准差通过均方偏差公式核对。五折标准化均值与对应训练折均值核对。Bootstrap 模拟期望通过全部抽样序列枚举核对。结果目录保存逐折指标、逐记录预测或逐轮损失，可追溯汇总值。

六、参考文献
## 6.1 课程资料与官方文档
### 6.1.1 参考来源
[1] 课程配套资料。《第 10 讲工作单》student-worksheet.md、《集成学习与 Bootstrapping》slides/ensemble-pbl.pptx，当前文件夹版本，参见 A–H 活动及课件第 5 页。
[2] 课程数据说明。data/README.md，以及 scripts/demo_ensemble.py，当前文件夹版本。
[3] UCI Machine Learning Repository. Breast Cancer Wisconsin (Diagnostic). DOI 10.24432/C5DW2B. https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic
[4] XGBoost Developers. Introduction to Boosted Trees. 访问于 2026 年 12 月 17 日。https://xgboost.readthedocs.io/en/stable/tutorials/model.html
[5] LightGBM Developers. Features. 访问于 2026 年 12 月 17 日。https://lightgbm.readthedocs.io/en/stable/Features.html
[6] scikit-learn Developers. HistGradientBoostingClassifier. 访问于 2026 年 12 月 17 日。https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html
'''


def normalize_headings(text):
    lines = []
    for line in text.splitlines():
        line = re.sub(r'（活动 [A-H]）', '', line)
        if line.startswith('### '):
            line = line.replace('样本 B 的硬投票与软投票', '硬投票与软投票手算')
        lines.append(line)
    return '\n'.join(lines)


TEXT = normalize_headings(TEXT)


def format_cell(cell, header=False):
    for paragraph in cell.paragraphs:
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.keep_with_next = False
        for run in paragraph.runs:
            run.font.size = Pt(10)
            run.bold = header
    if header:
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), 'E8EDF1')
        cell._tc.get_or_add_tcPr().append(shading)


def build_docx():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(.9)
    section.left_margin = section.right_margin = Inches(.85)
    for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Heading 3', 'Caption']:
        style = doc.styles[name]
        style.font.name = 'Times New Roman'
        style.font.color.rgb = RGBColor(0, 0, 0)
        fonts = style.element.get_or_add_rPr().rFonts
        for attribute in ['asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme']:
            fonts.attrib.pop(qn('w:' + attribute), None)
        fonts.set(qn('w:eastAsia'), '宋体')
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.1
    doc.styles['Normal'].font.size = Pt(12)
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr'):
        border.getparent().remove(border)
    for name, size in [('Title', 18), ('Heading 1', 16), ('Heading 2', 14), ('Heading 3', 12)]:
        doc.styles[name].font.size = Pt(size)
        doc.styles[name].font.bold = True
        doc.styles[name].element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '黑体')
        doc.styles[name].paragraph_format.keep_with_next = True
    doc.styles['Heading 1'].paragraph_format.space_before = Pt(14)
    doc.styles['Heading 2'].paragraph_format.space_before = Pt(10)
    doc.styles['Caption'].font.size = Pt(10)
    doc.styles['Caption'].font.italic = False
    doc.core_properties.title = '集成学习与 Bootstrapping 实验报告'
    doc.core_properties.subject = 'WDBC 数据的集成学习实验与内部评价'
    doc.core_properties.author = ''
    lines = TEXT.strip().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if i == 0:
            p = doc.add_paragraph(line, 'Title')
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [x.strip() for x in lines[i].strip('|').split('|')]
                if not all(re.fullmatch('[-:]+', x) for x in cells):
                    rows.append(cells)
                i += 1
            table = doc.add_table(rows=0, cols=len(rows[0]))
            table.style = 'Table Grid'
            for index, cells in enumerate(rows):
                row = table.add_row()
                for cell, text in zip(row.cells, cells):
                    cell.text = text
                    format_cell(cell, index == 0)
                    if len(rows) <= 5 and index < len(rows) - 1:
                        for paragraph in cell.paragraphs:
                            paragraph.paragraph_format.keep_with_next = True
                if index == 0:
                    repeat = OxmlElement('w:tblHeader')
                    row._tr.get_or_add_trPr().append(repeat)
                cant_split = OxmlElement('w:cantSplit')
                row._tr.get_or_add_trPr().append(cant_split)
            continue
        elif line.startswith('!['):
            match = re.fullmatch(r'!\[(.*?)\]\((.*?)\)', line)
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(BASE / match[2]), width=Inches(6.7))
            p = doc.add_paragraph(match[1], 'Caption')
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith('### '):
            doc.add_heading(line[4:], 3)
        elif line.startswith('## '):
            doc.add_heading(line[3:], 2)
        elif re.match('[一二三四五六]、', line):
            doc.add_heading(line, 1)
        else:
            p = doc.add_paragraph(line)
            if 'SHA256 为' in line or line.startswith('['):
                for run in p.runs:
                    run.font.size = Pt(10)
        i += 1
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)
    doc.save(BASE / '实验报告_正式版.docx')
    markdown = '# ' + TEXT.strip() + '\n'
    markdown = re.sub(r'(?m)^([一二三四五六]、.*)$', r'# \1', markdown)
    (BASE / '实验报告_正式版.md').write_text(markdown, encoding='utf-8')


if __name__ == '__main__':
    figures()
    build_docx()
    print('Formal Markdown and Word reports generated.')
