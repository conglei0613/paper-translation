# 双语对照 · 段落对齐

> 单元 id 直接沿用解析器（pdf-paper-parser）的块号：`p<页>b<块>`，页从 0 起；多块合并写作 `p0b9+p0b10`。在 `<name>.evidence.md` 与 `parsed.json.blocks[]` 中可按同一编号回查 bbox。

### `p0b2` · 标题 · p1 · [p0·b2]

**EN.** High throughput analysis of rare nanoparticles with deep-enhanced sensitivity via unsupervised denoising

**ZH.** 基于无监督去噪实现深度增强灵敏度的稀有纳米颗粒高通量分析

*译法依据：* 标题按中文语序重排：方式状语前置；deep-enhanced 为双关（deep learning + 深度增强），译“深度增强”；throughput 用锁定译名“通量”；rare 用“稀有”。

### `p0b3` · 元数据 · p1 · [p0·b3]

**EN.** Received: 23 April 2024

**ZH.** 收稿日期：2024 年 4 月 23 日

*译法依据：* Received 为投稿日期，译“收稿日期”；日期按中文习惯重排为年月日，数字 2024、23 保留。

### `p0b4` · 元数据 · p1 · [p0·b4]

**EN.** Accepted: 31 January 2025

**ZH.** 接受日期：2025 年 1 月 31 日

*译法依据：* Accepted 为录用日期；数字 2025、31 保留；与上一行同一句式。

### `p0b5` · 作者 · p1 · [p0·b5]

**EN.** Yuichiro Iwamoto 1,5, Benjamin Salmon 2,5, Yusuke Yoshioka3, Ryosuke Kojima 4, Alexander Krull 2 & Sadao Ota1

**ZH.** Yuichiro Iwamoto 1,5，Benjamin Salmon 2,5，Yusuke Yoshioka3，Ryosuke Kojima 4，Alexander Krull 2 与 Sadao Ota1

*译法依据：* 西文人名不音译；上标单位编号（1,5 / 2,5 / 3 / 4 / 2 / 1）全部原样保留，与单位列表一一对应；& 保留符号形式。

### `p0b7` · 摘要 · p1 · [p0·b7]

**EN.** The large-scale multiparametric analysis of individual nanoparticles is increasingly vital in the diverse ﬁelds of biology, medicine, and materials science. However, the current methods struggle with the tradeoff between measurement scalability and sensitivity, especially when identifying rare nanoparticles in heterogeneous mixtures. By developing and combining an unsupervised deep learning-based denoising method and an optoﬂuidic device tuned for nanoparticle detection, we realize a nanoparticle analyzer that simultaneously achieves high scalability, throughput, and sensitivity levels; we name this approach “Deep Nanometry” (DNM). DNM detects polystyrene beads with a detection of limit of 30 nm at a throughput of over 100,000 events/second. The sensitive and scalable DNM directly detects rare target extracellular vesicles (EVs) in non-puriﬁed serum, making up as little as 0.002% of the 1,214,392 total particles. Moreover, DNM accurately and sufﬁciently counts diagnostic marker EVs present in only 0.93% and 0.17% of particle detections in sera of colorectal cancer patients and healthy controls, demonstrating its potential application to the early detection of colorectal cancer.

**ZH.** 对单个纳米颗粒开展大规模多参数分析，在生物学、医学与材料科学的诸多领域中日益重要。然而，现有方法在测量可扩展性与灵敏度之间难以兼顾，尤其是在异质混合体系中识别稀有纳米颗粒时。为此，我们开发并耦合了一种基于无监督深度学习的去噪方法与一台面向纳米颗粒检测调校的光流控装置，实现了一台同时具备高可扩展性、高通量与高灵敏度的纳米颗粒分析仪；我们将这一方法命名为“深度纳米测量术”（Deep Nanometry，DNM）。DNM 可在超过 100,000 事件/秒的通量下，以 30 nm 的检出限检测聚苯乙烯微球。灵敏且可扩展的 DNM 能直接在未纯化血清中检出稀有目标细胞外囊泡（EVs），其数量仅占所测 1,214,392 个颗粒的 0.002%。此外，DNM 能准确而充分地计数结直肠癌患者与健康对照血清中仅占颗粒检出数 0.93% 与 0.17% 的诊断标志物 EVs，显示出其用于结直肠癌早期检测的潜力。

*译法依据：* 一句一段照原文；tradeoff 译“难以兼顾”；数字 100,000 / 30 nm / 1,214,392 / 0.002% / 0.93% / 0.17% 逐一保留；多参数、异质、无监督、光流控、聚苯乙烯微球、检出限、未纯化、结直肠癌、健康对照、诊断标志物、早期检测均取锁定术语。

### `p0b8` · 正文 · p1 · [p0·b8]

**EN.** The rapidly evolving ﬁeld of biological nanoparticle research, crucial to a wide range of biology1-3, medicine4,5, and material engineering6,7, urgently demands methods that can analyze both the physical and chemical properties of individual particles at a scale. Many key applications in these ﬁelds require both high sensitivity and scalability to enable high-resolution and comprehensive analysis of heterogeneous populations8,9, including the identiﬁcation of rare subpopulations within diverse samples. This requirement becomes more challenging with smaller particles, as efforts to enhance detection sensitivity often compromise throughput.

**ZH.** 生物纳米颗粒研究领域发展迅速，其成果对生物学1-3、医学4,5与材料工程6,7的广泛领域至关重要，因而迫切需要能够在规模化尺度上同时分析单个颗粒物理与化学性质的方法。这些领域的许多关键应用都同时要求高灵敏度与可扩展性，以便对异质群体8,9进行高分辨率、全面的分析，包括识别多样样品中的稀有亚群。颗粒越小，这一要求就越具挑战性，因为提升检测灵敏度的努力往往会牺牲通量。

*译法依据：* 长句拆为“背景—需求”两层；compromise throughput 译“牺牲通量”，保留让步关系；文献标记 1-3 / 4,5 / 6,7 / 8,9 按解析器文本形式（紧跟词后）原样保留数字，不改成上标以免与原文形式不一致。

### `p0b9+p0b10+p1b13` · 正文 · p1 · [p0·b9] … [p0·b10] … [p1·b13]

**EN.** For instance, extracellular vesicles (EVs), nano-sized lipid cargoes secreted by living cells, are intensively studied to reveal their important roles as intercellular communication tools10. Accurate and scalable proﬁling of EVs based on both size and markers is essential11,12 to understand their diverse functions in physiological processes and to pinpoint speciﬁc populations vital in pathological processes13,14. For small EVs, however, conventional high-sensitivity multi-parametric analysis techniques15-21 struggle with scalability, leading to limited statistical accuracy in detecting minor subpopulations. Critically, these techniques require sufﬁciently puriﬁed samples to detect the rare marker EVs, creating a substantial barrier to exploring the enormous diagnostic potential of EVs in complex body ﬂuids such as serum and plasma. The EV puriﬁcation process, dependent on laborious procedures and expensive equipment such as ultracentrifuges and sizeexclusion chromatography systems, severely limits practical clinical applications and may introduce variabilities depending on the separation methods22. Thus, there is a signiﬁcant need for a multiparametric nanoparticle analysis method that integrates high sensitivity with the ability to scale.

**ZH.** 以细胞外囊泡（EVs）为例，这类由活细胞分泌的纳米级脂质货物正被深入研究，以揭示其作为细胞间通讯工具10的重要作用。基于尺寸与标志物对 EVs 进行准确且可扩展的表征，对于理解其在生理过程中的多样功能、并锁定病理过程中关键的特定群体13,14至关重要11,12。然而对于小细胞外囊泡，常规的高灵敏度多参数分析技术15-21在可扩展性上存在困难，导致检测少量亚群时统计准确度有限。尤为关键的是，这些技术要求样品充分纯化才能检出稀有的标志物 EVs，这为探索 EVs 在血清、血浆等复杂体液中的巨大诊断潜力设置了实质性障碍。EV 纯化流程依赖繁琐的操作与超速离心机、尺寸排阻色谱系统等昂贵设备，严重制约了实际临床应用，并且可能因分离方法22不同而引入变异。因此，亟需一种兼具高灵敏度与可扩展能力的多参数纳米颗粒分析方法。

*译法依据：* 本段为跨栏+跨页接续段（解析器留 p0b9/p0b10/p1b13 三块，译文合为一段，单元号即三块串联）；critically 译“尤为关键的是”保留强调；barrier 译“实质性障碍”；文献标记 10 / 11,12 / 13,14 / 15-21 / 22 全部保留；注意解析器把 size-exclusion 连写成 sizeexclusion，术语仍按“尺寸排阻色谱”处理。

### `p0b11` · 作者单位 · p1 · [p0·b11]

**EN.** 1Research Center for Advanced Science and Technology, The University of Tokyo, Meguro 4-6-1, Shibuya, Tokyo, Japan. 2School of Computer Science, University of Birmingham, Birmingham, UK. 3Department of Molecular and Cellular Medicine, Institute of Medical Science, Tokyo Medical University, Nishishinjuku 6-7-1, Shinjuku, Tokyo, Japan. 4Graduate School of Medicine, The University of Tokyo, Hongo 7-3-1, Bunkyo, Tokyo, Japan. 5These authors contributed equally: Yuichiro Iwamoto, Benjamin Salmon. e-mail: a.f.f.krull@bham.ac.uk; sadaota@g.ecc.u-tokyo.ac.jp

**ZH.** 1 东京大学先端科学技术研究中心（Research Center for Advanced Science and Technology, The University of Tokyo），日本东京都涩谷区目黑 4-6-1。2 英国伯明翰大学计算机学院（School of Computer Science, University of Birmingham）。3 东京医科大学医学研究所分子与细胞医学系（Department of Molecular and Cellular Medicine, Institute of Medical Science, Tokyo Medical University），日本东京都新宿区西新宿 6-7-1。4 东京大学医学研究生院（Graduate School of Medicine, The University of Tokyo），日本东京都文京区本乡 7-3-1。5 Yuichiro Iwamoto 与 Benjamin Salmon 对本文贡献相同。电子邮箱：a.f.f.krull@bham.ac.uk；sadaota@g.ecc.u-tokyo.ac.jp

*译法依据：* 机构名“中文通名（英文原形）”双写，便于回查；门牌 4-6-1 / 6-7-1 / 7-3-1 原样保留；单位序号 1–5 保留以对应作者上标；邮箱按标识符保留原形；These authors contributed equally 译“对本文贡献相同”。

### `p1b14` · 正文 · p2 · [p1·b14]

**EN.** To address this challenge, here we develop a multiparametric nanoparticle analyzer with unparalleled sensitivity, throughput, and scalability by combining an optoﬂuidic apparatus tailored for nanoparticle analysis with an unsupervised deep learning-based denoising approach, which we call “Deep Nanometry” (DNM). This unsupervised approach requires only an empty-water time series in addition to the particle time series to be denoised itself for training a deep learningbased model; the model removes instrument- and environmentspeciﬁc noises and recovers very weak particle signals that were otherwise dismissed. DNM detects polystyrene beads as small as 30 nm based on theoretical ﬁtting of experimental measurements within the size distribution of 40 nm beads at a throughput of over 100,000 events/second (Supplementary ﬁg. 1, Supplementary ﬁg. 12) and scale up to millions of events. This scalable measurement system enables us to detect rare EVs representing 0.002% of the 1,214,392 total particles detected in serum without puriﬁcation. We demonstrate the cancer detection by accurately identifying CD9 and CD147 doublepositive EVs23 in 0.93% of colorectal cancer patient samples and 0.17% of healthy controls, achieving signiﬁcant diagnostic accuracy at p < 0.05.

**ZH.** 为应对这一挑战，我们将一台为纳米颗粒分析定制的光流控装置与一种基于无监督深度学习的去噪方法相结合，研制出灵敏度、通量与可扩展性均无与伦比的多参数纳米颗粒分析仪，并将其命名为“深度纳米测量术”（DNM）。这种无监督方法除待去噪的颗粒时间序列之外，仅需一条纯水时间序列即可训练基于深度学习的模型；该模型可去除仪器与环境特定的噪声，并恢复原本会被丢弃的极弱颗粒信号。DNM 依据对实验测量值的理论拟合，在 40 nm 微球尺寸分布内、超过 100,000 事件/秒的通量下检出小至 30 nm 的聚苯乙烯微球（补充图 1、补充图 12），并可扩展至上百万个事件。这一可扩展的测量系统使我们能够在未经纯化的血清中检出仅占所测 1,214,392 个颗粒 0.002% 的稀有 EVs。我们通过准确识别结直肠癌患者样品中 0.93% 与健康对照中 0.17% 的 CD9 与 CD147 双阳性 EVs23，在 p < 0.05 水平上取得显著诊断准确度，从而展示了癌症检测能力。

*译法依据：* unparalleled 译“无与伦比”保留程度；otherwise dismissed 译“原本会被丢弃”体现反事实；CD9/CD147 基因名保留原文；p < 0.05 与小于号原样；数字 30 nm / 40 nm / 100,000 / 1,214,392 / 0.002% / 0.93% / 0.17% 全保留；补充图编号 1、12 保留。

### `p1b15` · 章节标题 · p2 · [p1·b15]

**EN.** Results

**ZH.** 结果

*译法依据：* 章节标题，按锁定词表 Results→“结果”，保留独立层级。

### `p1b16` · 章节标题 · p2 · [p1·b16]

**EN.** Apparatus and denoising workﬂow for DNM

**ZH.** DNM 的装置与去噪工作流程

*译法依据：* 二级标题；Apparatus 指仪器装置而非“设备清单”，译“装置”；workflow 译“工作流程”；DNM 保留缩写。

### `p1b17` · 正文 · p2 · [p1·b17]

**EN.** In DNM, we establish an optoﬂuidic apparatus speciﬁcally tailored for nanoparticle measurement, as depicted in Fig. 1a. Aiming for sensitive, high-throughput and large-scale measurements, we employ a hydrodynamic focusing technique to form a stable, narrow, and rapidly ﬂowing stream of nanoparticles with a focusing width below 2 µm. Particle detection sensitivity is achieved by tightly focusing a 408 nm laser to produce an elliptical-shaped illumination area with an energy density of 12.5 kW/mm2, collecting side scatters with an objective lens possessing a high numerical aperture (NA = 0.95), and applying an optimized spatial ﬁlter with a size of 4 µm in the conjugate image plane to remove non-particle-derived signals (Supplementary Fig. 2).

**ZH.** 在 DNM 中，我们搭建了一台专为纳米颗粒测量定制的光流控装置，如图 1a 所示。为实现灵敏、高通量与大尺度测量，我们采用流体动力聚焦技术，形成稳定、狭窄且快速流动的纳米颗粒流，其聚焦宽度小于 2 µm。颗粒检测灵敏度通过以下方式实现：将 408 nm 激光器紧聚焦，形成能量密度为 12.5 kW/mm² 的椭圆形照明区域；用高数值孔径（NA = 0.95）物镜收集侧向散射光；并在共轭像面处加装尺寸为 4 µm 的优化空间滤波器，以去除并非源自颗粒的信号（补充图 2）。

*译法依据：* 英文三重并列改为中文“通过以下方式实现：…；…；…”分号列举；2 µm、408 nm、12.5 kW/mm²、4 µm 数值与单位逐一保留（原文写作 kW/mm2，上标形式等价）；NA = 0.95 保留等号与缩写；图 1a、补充图 2 编号保留。

### `p1b20` · 正文 · p2 · [p1·b20]

**EN.** In the analysis pipeline of DNM, we develop a deep learning-based one-dimensional (1D) unsupervised denoising method to identify and quantify very weak scattering of nanoparticles buried in various background noises (Fig. 1b, Supplementary Fig. 3a). Speciﬁcally, we recover noise-free clean particle signals (including the time-series signals between the detected particles) from a given noisy measurement. Our method is a 1D adaptation of a recently developed image denoising approach24 and has three distinct advantages over other denoising approaches. The ﬁrst is that, by being deep learning-based, it allows us to automatically identify optimal parameters to remove complex noise that varies depending on environments and experimental and instrumental settings. Conventional design-based methods such as Gaussian ﬁlters require manual setting of parameters, making it practically difﬁcult to identify the appropriate parameters for the complexity of the noise on each experiment25,26. Secondly, by being unsupervised, clean, noise-free data are not necessary for training the system, and instead only the background noise and the very data to be denoised are necessary (Fig. 1b, Supplementary Fig. 3a). In contrast to the common supervised approach27,28, which requires pairs of clean and noise-free data, unsupervised denoising is particularly impactful in nanoparticle analysis, where it is difﬁcult to experimentally obtain noise-free data. Finally, our method acknowledges the ill-posed-ness of the denoising problem, where inﬁnitely many possible clean signals can explain a given noisy measurement29, by estimating the probability distribution over possible denoised signals for a given noisy measurement. This enables us to randomly sample denoised estimates.

**ZH.** 在 DNM 的分析流程中，我们开发了一种基于深度学习的一维（1D）无监督去噪方法，用于识别并定量那些被各类背景噪声淹没的极弱纳米颗粒散射信号（图 1b、补充图 3a）。具体而言，我们从给定的含噪测量中恢复出无噪声的干净颗粒信号（包括被检出颗粒之间的时间序列信号）。该方法是近期一种图像去噪方法24在一维数据上的改造，相较其他去噪方法具有三点明显优势。其一，由于基于深度学习，它能自动确定最优参数，以去除随环境、实验与仪器设置而变化的复杂噪声。高斯滤波等传统基于设计的方法需要人工设定参数，面对每次实验中噪声的复杂程度，实际上很难确定合适参数25,26。其二，由于是无监督的，训练系统无需干净的无噪声数据，只需背景噪声与待去噪数据本身（图 1b、补充图 3a）。与需要成对干净数据的常见有监督方法27,28不同，无监督去噪在纳米颗粒分析中尤为有效，因为该场景下难以通过实验获得无噪声数据。其三，我们的方法正视去噪问题的不适定性——即存在无穷多个可能的干净信号可以解释同一含噪测量——通过对给定含噪测量下可能去噪信号的概率分布29进行估计，从而能够随机采样得到去噪估计。

*译法依据：* The first / Secondly / Finally 译“其一 / 其二 / 其三”，保留三点并列骨架；“不适定性”用数学锁定译名（ill-posed）并加破折号解释；文献 24 / 25,26 / 27,28 / 29 保留（解析器把它们作为行内数字保留，译文同样以行内数字形式保留）。

### `p1b21+p1b22` · 正文 · p2 · [p1·b21] … [p1·b22]

**EN.** Our denoising approach assumes that a measured noisy time series, x = s + n, x 2 RT , is the sum of the measured signal intensity originating from the light scattered by particles (particle signal) s 2 RT and signal-independent background noise n 2 RT , where T is time series length. The particle signal s is affected by shot noise with a variance that depends linearly on the unknown underlying clean signal. The background noise n has a ﬁxed variance and is independent of the particle signal30, and we therefore describe it as sampled from probability distribution pðnÞ. Our denoising method removes signalindependent noise to recover the particle signal. Even though it is currently not able to remove the remaining shot noise, we

**ZH.** 我们的去噪方法假设：含噪测量得到的时间序列 x = s + n（x ∈ ℝ^T）是两部分之和——源于颗粒光散射的测量信号强度（颗粒信号）s ∈ ℝ^T，以及与信号无关的背景噪声 n ∈ ℝ^T；其中 T 为时间序列长度。颗粒信号 s 受散粒噪声影响，其方差与未知的真实干净信号呈线性关系。背景噪声 n 的方差固定，且与颗粒信号30无关，因此我们将其描述为从概率分布 p(n) 中采样得到。我们的去噪方法去除与信号无关的噪声以恢复颗粒信号。尽管目前尚无法去除残余的散粒噪声，但我们……

*译法依据：* 原文该处公式经文字层解码损坏（“∈”解析为“2”、上标 T 位置错乱、p(n) 显示为 pðnÞ，解析器已标 glyph_loss），译文按数学语境复原为 x = s + n、x/s/n ∈ ℝ^T、p(n)，属推断性复原，须按原图核对；末句在页末截断（原文续至第 3 页），以省略号明示不完整而非补写；文献 30 保留。

### `fig:fig1-0` · 图区 · p2 · [fig:fig1-0]

**ZH.** （不译）

*译法依据：* 图区（无可译文字）；图内文字由解析器隔离在 inner_text

### `p1b23` · 图注补充 · p2 · [p1·b23]

**EN.** ※CNN: Convolutional Neural Network

**ZH.** ※CNN：卷积神经网络

*译法依据：* 图注补充说明（缩写表）；CNN 保留英文原形（keep_en），冒号改为中文全角。

### `p1b18+p1b24` · 题注 · p2 · [p1·b18] … [p1·b24]

**EN.** Fig. 1 | Deep Nanometry (DNM): a highly sensitive, high-throughput, scalable multiparametric nanoparticle analyzer that combines specialized optoﬂuidic measurements with unsupervised deep learning-based noise reduction. a Schematic of the optoﬂuidic apparatus tailored for nanoparticle detection and analysis purposes. A hydrodynamic focusing method is used to tightly focus the stream of nanoparticles through the tightly focused light beam. Scattering and ﬂuorescence photons emitted by the particles pass through a spatial ﬁlter to remove the noise coming from outside the focal point and are detected using different photomultiplier tubes (PMTs). b Conceptual diagram of the unsupervised denoising method. The ﬁrst model, an autoregressive CNN, is trained to model background noise in the measurement system. The second model, incorporating the ﬁrst, is a VAE trained to model the particle signals. Finally, we obtain a consensus solution by randomly sampling many possible solutions from the trained signal model and calculating their median. This denoising approach allows us to push down the noise ﬂoor and increase the separation between particle peaks and noise, ultimately enabling the detection of smaller particles.

**ZH.** 图 1 | 深度纳米测量术（DNM）：一台将专用光流控测量与基于无监督深度学习的去噪方法相结合的高灵敏、高通量、可扩展多参数纳米颗粒分析仪。a，为纳米颗粒检测与分析定制的光流控装置示意图。采用流体动力聚焦方法，使纳米颗粒流紧束通过紧聚焦光束。颗粒发出的散射光与荧光光子经空间滤波器去除焦点以外的噪声，并由不同的光电倍增管（PMTs）检测。b，无监督去噪方法的概念图。第一个模型是自回归 CNN，用于对测量系统中的背景噪声建模。第二个模型在前者基础上引入，是用于对颗粒信号建模的 VAE。最后，我们从训练好的信号模型中随机采样大量可能解并取其中位数，得到一致解。该去噪方法使我们能够压低噪声基底、增大颗粒峰与噪声之间的间隔，最终实现更小颗粒的检测。

*译法依据：* 图注按“图号 | 标题句 + a、b 分述”结构保留，图号与面板字母 a/b 不译不删；PMTs、CNN、VAE 保留英文缩写；原文题注用 noise reduction、正文用 denoising，中文按术语表统一为“去噪”（源文用词差异记于此）；本单元由解析器标记 caption_part 的两块合并。
