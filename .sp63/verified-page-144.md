## Приложение И

**Учет косвенного армирования при расчете внецентренно сжатых элементов на основе нелинейной деформационной модели**

**И.1** Расчет внецентренно сжатых стержневых элементов из тяжелого или мелкозернистого бетона с косвенным армированием на основе нелинейной деформационной модели следует производить согласно 8.1.20 – 8.1.30 и И.2 – И.4.

**И.2** Жесткостные характеристики $D_{ij}$ ($i,j$ – 1,2,3) в уравнениях (8.39) – (8.41) для определения деформаций бетона и арматуры в нормальном сечении элементов с косвенным армированием следует определять по формулам:

$$D_{11}=\sum_{i}A_{bi}\cdot Z_{bxi}^{2}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot Z_{sxj}^{2}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot Z_{bxk}^{2}\cdot E_b\cdot\nu_{bk}\tag{И.1}$$

$$D_{22}=\sum_{i}A_{bi}\cdot Z_{byi}^{2}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot Z_{syj}^{2}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot Z_{byk}^{2}\cdot E_b\cdot\nu_{bk}\tag{И.2}$$

$$D_{12}=\sum_{i}A_{bi}\cdot Z_{bxi}\cdot Z_{byi}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot Z_{sxj}\cdot Z_{syj}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot Z_{bxk}\cdot Z_{byk}\cdot E_b\cdot\nu_{bk}\tag{И.3}$$

$$D_{13}=\sum_{i}A_{bi}\cdot Z_{bxi}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot Z_{sxj}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot Z_{bxk}\cdot E_b\cdot\nu_{bk}\tag{И.4}$$

$$D_{23}=\sum_{i}A_{bi}\cdot Z_{byi}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot Z_{syj}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot Z_{byk}\cdot E_b\cdot\nu_{bk}\tag{И.5}$$

$$D_{33}=\sum_{i}A_{bi}\cdot E_b\cdot\nu_{bi}+\sum_{j}A_{sj}\cdot E_{sj}\cdot\nu_{sj}+\sum_{k}A_{bk}\cdot E_b\cdot\nu_{bk}\tag{И.6}$$

где $A_{bk}$, $Z_{bxk}$, $Z_{byk}$ – площадь, координаты центра тяжести $k$-го сжатого участка бетона с косвенным армированием и напряжение на уровне его центра тяжести;

$\nu_{bk}$ – коэффициент упругости бетона с косвенным армированием $k$-го участка;

остальные обозначения – см. 8.1.23.

Допускается в формулах (И.1) – (И.6) принимать $A_{bi}=0$.

**И.3** Значения коэффициента $\nu_{bk}$ следует определять по диаграмме деформирования бетона с косвенным армированием при осевом сжатии.

При использовании двухлинейных или трехлинейных диаграмм в зависимостях (6.5) – (6.9) вместо характеристик бетона $R_b$, $\varepsilon_{b0}$ и $\varepsilon_{b2}$ следует использовать характеристики бетона с косвенным армированием $R_{b,red}$, $\varepsilon_{b0,red}$ и $\varepsilon_{b2,red}$:

$$R_{b,red}=R_b+\varphi\cdot\mu_{xy}\cdot R_{s,xy}\tag{И.7}$$

$$\varepsilon_{b0,red}=\varepsilon_{b0}+0{,}02\cdot\alpha_{red}\tag{И.8}$$

$$\varepsilon_{b2,red}=\varepsilon_{b2}\cdot\frac{\varepsilon_{b0,red}}{\varepsilon_{b0}}\tag{И.9}$$

где $R_{s,xy}$ – расчетное сопротивление арматуры сеток косвенного армирования;

$$\mu_{xy}=\frac{n_x\cdot A_{sx}\cdot l_x+n_y\cdot A_{sy}\cdot l_y}{A_{ef}\cdot s}\tag{И.10}$$

здесь $n_x$, $A_{sx}$, $l_x$ – число стержней, площадь поперечного сечения и длина сетки соответственно (по осям крайних стержней) в одном направлении;

$n_y$, $A_{sy}$, $l_y$ – то же, в другом направлении;
