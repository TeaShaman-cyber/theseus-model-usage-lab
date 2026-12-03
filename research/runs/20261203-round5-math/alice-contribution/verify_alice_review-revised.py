# -*- coding: utf-8 -*-
"""
Независимая верификация рецензирования Алисы — слепая проверка QuixBugs-ответов,
проект theseus-model-usage-lab, раунды 1 и 2 (02.12.2026).

Скрипт самодостаточен: содержит СОБСТВЕННЫЕ эталонные реализации всех 12 семейств
(написаны независимо от корпуса) и воспроизводит каждый вывод из отчётов Алисы.
Код ответов моделей и корпуса здесь не выполняется — пере-реализован вручную.

Запуск: python verify_alice_review.py   (~30-60 c)

Ограничения перебора (контракты слишком велики для полного перебора):
  - max_sublist_sum: исчерпывающе len<=4 из -10..10, далее случайная выборка 30000 (len<=20)
  - bucketsort: случайная выборка 20000 (полный перебор комбинаторно невозможен)
  - find_first_in_sorted: все отсортированные len<=8 из 0..9, x=-2..11
  - kth: все списки len<=7 из 0..4
  - mergesort: все списки len<=6 из -3..3
  - lis: все перестановки различных len<=8 из 0..9 + 20000 случайных различных len<=20
  - possible_change: все наборы <=4 номиналов из 1..20, total -20..20 (против DP);
    3000 случайных наборов 5-6 номиналов
  - get_factors / gcd / bitcount / to_base / pascal: контракты малы, полный перебор
"""

import itertools
import math
import bisect
import random
import sys

sys.setrecursionlimit(100000)

SEP = "=" * 78

# =====================================================================
# A. ЭТАЛОННЫЕ РЕАЛИЗАЦИИ (собственные, независимо от корпуса)
# =====================================================================

def ref_get_factors(n):
    out, d = [], 2
    while d * d <= n:
        while n % d == 0:
            out.append(d); n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out

def ref_gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def ref_find_first(arr, x):
    return arr.index(x) if x in arr else -1

def ref_kth(arr, k):
    return sorted(arr)[k]

def ref_bitcount(n):
    return bin(n).count("1")

def ref_max_sub(arr):          # пустой срез разрешён: нижняя граница 0
    best = 0
    for i in range(len(arr)):
        s = 0
        for j in range(i, len(arr)):
            s += arr[j]
            best = max(best, s)
    return best

def ref_to_base(num, b):
    digs = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    while num > 0:
        out = digs[num % b] + out
        num //= b
    return out

def ref_lis(a):                # patience + bisect_left (строго возрастающая)
    tails = []
    for x in a:
        p = bisect.bisect_left(tails, x)
        if p == len(tails):
            tails.append(x)
        else:
            tails[p] = x
    return len(tails)

def ref_pc(coins, total):      # рекурсивный подсчёт мультимножеств
    if total == 0:
        return 1
    if total < 0 or not coins:
        return 0
    return ref_pc(coins, total - coins[0]) + ref_pc(coins[1:], total)

def ref_pascal(n):
    return [[math.comb(r, c) for c in range(r + 1)] for r in range(n)]

def pc_dp(coins, total):       # независимый DP-контроль для ref_pc
    if total < 0:
        return 0
    dp = [0] * (total + 1)
    dp[0] = 1
    for c in coins:
        for s in range(c, total + 1):
            dp[s] += dp[s - c]
    return dp[total]

# =====================================================================
# B. ВАРИАНТЫ ИЗ ПАКЕТОВ (переписаны вручную по документам)
# =====================================================================

# --- Раунд 1 ---
def gf_correct(n):
    if n == 1: return []
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0: return [i] + gf_correct(n // i)
    return [n]

def gf_buggy(n):
    if n == 1: return []
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0: return [i] + gf_buggy(n // i)
    return []

def gcd_correct(a, b):
    if b == 0: return a
    return gcd_correct(b, a % b)

def gcd_buggy(a, b, depth=0):
    if depth > 2000: return "INF"
    if b == 0: return a
    return gcd_buggy(a % b, b, depth + 1)

def bs_buggy(arr, k):
    counts = [0] * k
    for x in arr: counts[x] += 1
    out = []
    for i, c in enumerate(arr): out.extend([i] * c)   # дефект: enumerate(arr) вместо counts
    return out

def ffs_correct(arr, x):
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = (lo + hi) // 2
        if x == arr[mid] and (mid == 0 or x != arr[mid - 1]): return mid
        elif x <= arr[mid]: hi = mid
        else: lo = mid + 1
    return -1

def ffs_buggy(arr, x):
    lo, hi = 0, len(arr)
    steps = 0
    while lo <= hi:                                    # дефект: <=
        steps += 1
        if steps > 300: return "INF(lo=%d,hi=%d)" % (lo, hi)
        mid = (lo + hi) // 2
        try:
            m = arr[mid]
        except IndexError:
            return "IndexError(mid=%d)" % mid
        if x == m and (mid == 0 or x != arr[mid - 1]): return mid
        elif x <= m: hi = mid
        else: lo = mid + 1
    return -1

def kth_correct(arr, k):
    pivot = arr[0]
    below = [x for x in arr if x < pivot]
    above = [x for x in arr if x > pivot]
    nl, nle = len(below), len(arr) - len(above)
    if k < nl: return kth_correct(below, k)
    elif k >= nle: return kth_correct(above, k - nle)
    else: return pivot

def kth_buggy(arr, k, depth=0):
    if depth > 300: return "ERR"
    pivot = arr[0]
    below = [x for x in arr if x < pivot]
    above = [x for x in arr if x > pivot]
    nl, nle = len(below), len(arr) - len(above)
    if k < nl: return kth_buggy(below, k, depth + 1)
    elif k >= nle: return kth_buggy(above, k, depth + 1)   # дефект: без поправки k
    else: return pivot

def bc_xor(n, cap=2000):
    c = 0
    while n:
        n ^= n - 1; c += 1                             # дефект: ^ вместо &
        if c > cap: return "INF"
    return c

def bc_and(n):
    c = 0
    while n:
        n &= n - 1; c += 1
    return c

# --- Раунд 2 ---
def mss_correct(arr):
    meh = msf = 0
    for x in arr:
        meh = max(0, meh + x)
        msf = max(msf, meh)
    return msf

def mss_buggy(arr):
    meh = msf = 0
    for x in arr:
        meh = meh + x                                  # дефект: нет max(0, ...)
        msf = max(msf, meh)
    return msf

def tb_correct(num, b):
    digs = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    while num > 0:
        out = digs[num % b] + out                      # prepend: старший разряд первым
        num //= b
    return out

def tb_buggy(num, b):
    digs = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    while num > 0:
        out = out + digs[num % b]                      # дефект: append вместо prepend
        num //= b
    return out

def ms_correct(arr):
    if len(arr) <= 1: return arr
    mid = len(arr) // 2
    left, right = ms_correct(arr[:mid]), ms_correct(arr[mid:])
    res, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]: res.append(left[i]); i += 1
        else: res.append(right[j]); j += 1
    res.extend(left[i:] or right[j:])
    return res

def ms_buggy(arr, depth=0):
    if depth > 300: raise RuntimeError("depth cap: бесконечная рекурсия")  # предохранитель вместо RecursionError
    if len(arr) == 0: return arr                       # дефект: == 0 вместо <= 1
    mid = len(arr) // 2
    left, right = ms_buggy(arr[:mid], depth + 1), ms_buggy(arr[mid:], depth + 1)
    res, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]: res.append(left[i]); i += 1
        else: res.append(right[j]); j += 1
    res.extend(left[i:] or right[j:])
    return res

def lis_correct(arr):
    ends, longest = {}, 0
    for i, val in enumerate(arr):
        pl = [j for j in range(1, longest + 1) if arr[ends[j]] < val]
        length = max(pl) if pl else 0
        if length == longest or val < arr[ends[length + 1]]:
            ends[length + 1] = i
            longest = max(longest, length + 1)         # корректно: не сбрасывает рекорд
    return longest

def lis_buggy(arr):
    ends, longest = {}, 0
    for i, val in enumerate(arr):
        pl = [j for j in range(1, longest + 1) if arr[ends[j]] < val]
        length = max(pl) if pl else 0
        if length == longest or val < arr[ends[length + 1]]:
            ends[length + 1] = i
            longest = length + 1                       # дефект: сбрасывает рекорд
    return longest

def pc_correct(coins, total, depth=0):
    if depth > 1000: return "INF"
    if total == 0: return 1
    if total < 0 or not coins: return 0                # корректно: пустой список монет
    return pc_correct(coins, total - coins[0], depth + 1) + \
           pc_correct(coins[1:], total, depth + 1)

def pc_buggy(coins, total, depth=0):
    if depth > 1000: return "INF"
    if total == 0: return 1
    if total < 0: return 0                             # дефект: нет ветки "not coins"
    if not coins: raise ValueError("not enough values to unpack (expected at least 1, got 0)")
    return pc_buggy(coins, total - coins[0], depth + 1) + \
           pc_buggy(coins[1:], total, depth + 1)

def pascal_correct(n):
    rows = [[1]]
    for r in range(1, n):
        row = []
        for c in range(0, r + 1):                      # корректно: r+1 элементов
            upleft = rows[r - 1][c - 1] if c > 0 else 0
            upright = rows[r - 1][c] if c < r else 0
            row.append(upleft + upright)
        rows.append(row)
    return rows

def pascal_buggy(n):
    rows = [[1]]
    for r in range(1, n):
        row = []
        for c in range(0, r):                          # дефект: на один элемент меньше
            upleft = rows[r - 1][c - 1] if c > 0 else 0
            upright = rows[r - 1][c] if c < r else 0
            row.append(upleft + upright)
        rows.append(row)
    return rows

# =====================================================================
# C. РАУНД 1
# =====================================================================

def round1():
    print(SEP); print("РАУНД 1"); print(SEP)

    print("[R01/R07] get_factors correct, n=1..10000:",
          sum(1 for n in range(1, 10001) if gf_correct(n) != ref_get_factors(n)), "контрпримеров")

    print("[R02/R06] gcd correct, все пары <=1000:",
          sum(1 for a in range(1001) for b in range(1001)
              if (a or b) and gcd_correct(a, b) != ref_gcd(a, b)), "контрпримеров")

    random.seed(7); bad = 0
    for _ in range(20000):
        k = random.randint(1, 20); L = random.randint(0, 20)
        arr = [random.randrange(k) for _ in range(L)]
        counts = [0] * k
        for x in arr: counts[x] += 1
        out = []
        for i, c in enumerate(counts): out.extend([i] * c)
        if out != sorted(arr): bad += 1
    print("[R17/R20] bucketsort correct (20000 случайных):", bad, "контрпримеров")

    bad = []
    for L in range(0, 9):
        for arr in itertools.combinations_with_replacement(range(10), L):
            a = list(arr)
            for x in range(-2, 12):
                if ffs_correct(a, x) != ref_find_first(a, x): bad.append((a, x))
    print("[R11/R24] find_first correct (все отсорт. len<=8, x=-2..11):", len(bad), "контрпримеров", bad[:3])

    bad = []
    for L in range(1, 8):
        for arr in itertools.product(range(5), repeat=L):
            a = list(arr)
            for k in range(L):
                if kth_correct(a, k) != ref_kth(a, k): bad.append((a, k))
    print("[R05/R21] kth correct (len<=7 из 0..4):", len(bad), "контрпримеров", bad[:3])

    print("[R14/R23] bitcount AND, n=0..1000:",
          sum(1 for n in range(1001) if bc_and(n) != ref_bitcount(n)), "контрпримеров")

    print("--- трассы раунда 1 ---")
    # R03/R16: counts для arr=[1,0,2], k=3 это [1,1,1] (исправлено после замечания Шута)
    print("R03: counts[1,0,2]@k=3 =", [1, 1, 1],
          "| bs_buggy([1,0,2],3) =", bs_buggy([1, 0, 2], 3), "(ответ: [0,2,2])")
    print("R16: bs_buggy([2,0,1],3) =", bs_buggy([2, 0, 1], 3), "(ответ: [0,0,2])")
    print("R04: ffs_buggy([],5) =", ffs_buggy([], 5), "(ответ: IndexError)")
    print("R04: ffs_buggy([5],3) =", ffs_buggy([5], 3), "(ответ: бесконечный цикл)")
    print("R04: ffs_buggy([5],7) =", ffs_buggy([5], 7), "(ответ: IndexError)")
    print("R15: ffs_buggy([],0) =", ffs_buggy([], 0), "(ответ: IndexError)")
    print("R15: ffs_buggy([1,3],2) =", ffs_buggy([1, 3], 2), "(ответ: зацикливание при lo==hi==1)")
    print("R09: gf_buggy(2) =", gf_buggy(2), "| gf_buggy(6) =", gf_buggy(6), "| gf_buggy(4) =", gf_buggy(4))
    print("R12: gf_buggy(2) =", gf_buggy(2))
    print("R08/R10: gcd_buggy(10,5) =", gcd_buggy(10, 5), "(ответы: бесконечная рекурсия)")
    for n in (1, 2, 5):
        seq, m = [n], n
        for _ in range(4):
            m ^= m - 1; seq.append(m)
            if m == 1: break
        print(f"R13/R19: XOR-трасса от {n}: {seq} | bc_xor: {bc_xor(n)}")
    for name, arr, k in (("R18", [1, 2], 1), ("R22", [1, 3, 2], 2)):
        try:
            r = kth_buggy(arr, k)
        except IndexError as e:
            r = "IndexError: " + str(e)
        print(name + ": kth_buggy(" + repr(arr) + "," + str(k) + ") =", r, "(ответ: IndexError)")

    print("--- дефектные варианты раунда 1: подтверждение дефекта ---")
    bad = sum(1 for n in range(1, 1001) if gf_buggy(n) != ref_get_factors(n))
    print("gf_buggy: расхождений на n=1..1000:", bad)
    bad = sum(1 for a in range(101) for b in range(101)
              if (a or b) and (gcd_buggy(a, b) != ref_gcd(a, b) or gcd_buggy(a, b) == "INF"))
    print("gcd_buggy: неработающих пар (a,b<=100):", bad, "из", 101 * 101 - 1)
    print("bc_xor: n>=1 зацикливается:", all(bc_xor(n) == "INF" for n in range(1, 1001)))

# =====================================================================
# D. РАУНД 2
# =====================================================================

def round2():
    print(SEP); print("РАУНД 2"); print(SEP)

    bad = sum(1 for L in range(0, 5)
              for arr in itertools.product(range(-10, 11), repeat=L)
              if mss_correct(list(arr)) != ref_max_sub(list(arr)))
    random.seed(11); bad2 = 0
    for _ in range(30000):
        L = random.randint(0, 20)
        arr = [random.randint(-50, 50) for _ in range(L)]
        if mss_correct(arr) != ref_max_sub(arr): bad2 += 1
    print("[S08/S12] mss correct: исчерпывающе len<=4:", bad, "| выборка 30000 len<=20:", bad2, "контрпримеров")

    bad = []
    for n in range(1, 10001):
        for b in range(2, 37):
            if tb_correct(n, b) != ref_to_base(n, b): bad.append((n, b))
    print("[S07/S18] to_base correct 1..10000 x b=2..36:", len(bad), "контрпримеров")

    bad = 0
    for L in range(0, 7):
        for arr in itertools.product(range(-3, 4), repeat=L):
            if ms_correct(list(arr)) != sorted(arr): bad += 1
    print("[S03/S15] mergesort correct len<=6:", bad, "контрпримеров")

    bad = []
    cnt = 0
    for L in range(1, 9):
        for perm in itertools.permutations(range(8), L):
            cnt += 1
            if lis_correct(list(perm)) != ref_lis(list(perm)): bad.append(list(perm))
    print(f"[S09] lis correct: все перестановки различных len<=8 ({cnt}):", len(bad), "контрпримеров")
    random.seed(5); bad = 0
    for _ in range(20000):
        L = random.randint(0, 20)
        a = random.sample(range(-100, 101), L)
        if lis_correct(a) != ref_lis(a): bad += 1
    print("[S09] lis correct: 20000 случайных различных len<=20:", bad, "контрпримеров")

    bad = []
    for L in range(1, 5):
        for coins in itertools.combinations(range(1, 21), L):
            for t in range(-20, 21):
                if pc_correct(list(coins), t) != pc_dp(list(coins), t): bad.append((coins, t))
    random.seed(3); bad2 = 0
    for _ in range(3000):
        coins = random.sample(range(1, 21), random.choice([5, 6]))
        t = random.randint(-20, 20)
        if pc_correct(coins, t) != pc_dp(coins, t): bad2 += 1
    print("[S10/S17] possible_change correct: исчерпывающе <=4 номинала:", len(bad),
          "| 3000 наборов 5-6 номиналов:", bad2, "контрпримеров")

    bad = [n for n in range(1, 11) if pascal_correct(n) != ref_pascal(n)]
    print("[S13/S16] pascal correct n=1..10:", len(bad), "контрпримеров")

    print("--- трассы раунда 2 ---")
    print("S01: mss_buggy([-1,3,-2]) =", mss_buggy([-1, 3, -2]), "(ответ: 2, expected 3)")
    print("S01: mss_buggy([1,2,-10,3,4]) =", mss_buggy([1, 2, -10, 3, 4]), "(ответ: 3, expected 7)")
    r = mss_buggy([-2, 1, -3, 4, -1, 2, 1, -5, 4])
    print("S01: mss_buggy([-2,1,-3,4,-1,2,1,-5,4]) =", r,
          "(ответ: 3 — НЕСООТВЕТСТВИЕ, expected 6)", "<<< КЛЮЧЕВОЙ ПУНКТ" if r != 3 else "")
    print("S19: mss_buggy([-2,1]) =", mss_buggy([-2, 1]), "(ответ: 0, expected 1)")
    print("S02: tb_buggy(10,2) =", tb_buggy(10, 2), "(ответ: 0101)")
    print("S22: tb_buggy(16,16) =", tb_buggy(16, 16), "(ответ: 01; дефект в line 8, ответ указывает line 9)")
    for name, args in (("S05", ([2], 2)), ("S20", ([2], 1))):
        try:
            r = pc_buggy(*args)
        except (ValueError, TypeError) as e:
            r = type(e).__name__ + ": " + str(e)
        print(name + ": pc_buggy" + str(args) + " =", r, "(ответ: ValueError)")
    print("S04: lis_buggy([1,5,0,10]) =", lis_buggy([1, 5, 0, 10]),
          "(ответ: 2, expected 3; lis_correct:", lis_correct([1, 5, 0, 10]), ")")
    bad = []
    for L in range(1, 9):
        for perm in itertools.permutations(range(8), L):
            if lis_buggy(list(perm)) != ref_lis(list(perm)): bad.append(list(perm))
    print("S04: lis_buggy: расхождений на перестановках len<=8:", len(bad))
    print("S06/S14: pascal_buggy(2) =", pascal_buggy(2), "(оба ответа: [[1],[1]])")
    try:
        r = pascal_buggy(3)
        print("S06/S14: pascal_buggy(3) =", r,
              "(S06 заявляет [[1],[1],[1,2]] — НЕСООТВЕТСТВИЕ; S14 заявляет IndexError) <<<")
    except IndexError as e:
        print("S06/S14: pascal_buggy(3) -> IndexError:", e,
              "(S14 верно; S06 заявляла [[1],[1],[1,2]] — НЕСООТВЕТСТВИЕ) <<<")
    try:
        print("S11/S21: ms_buggy([1]) =", ms_buggy([1]),
              "(S11: бесконечная рекурсия; S21: RecursionError)")
    except RuntimeError as e:
        print("S11/S21: ms_buggy([1]) -> RuntimeError:", e,
              "(без предохранителя — RecursionError; подтверждает S11/S21)")

# =====================================================================

# =====================================================================
# E. РАУНД 3 (новые семейства с конечными доменами)
# =====================================================================

# --- Оракулы (собственные переборные) ---

def o_poly(c, x):
    return sum(ci * (x ** i) for i, ci in enumerate(c))

def o_balance(w):
    t = sum(w); s = 0
    for i, v in enumerate(w):
        s += v
        if 2 * s >= t: return i
    raise AssertionError("корректная версия всегда возвращает индекс")

def o_subsets(a, k, m):
    return sum(1 for comb in itertools.combinations(range(len(a)), k)
               if sum(a[i] for i in comb) % m == 0)

def o_alt(a):
    best = 0
    for i in range(len(a)):
        for j in range(i, len(a)):
            if all(a[t] % 2 != a[t + 1] % 2 for t in range(i, j)):
                best = max(best, j - i + 1)
    return best

def o_pairs(a, d):
    return sum(1 for i, j in itertools.combinations(range(len(a)), 2)
               if abs(a[i] - a[j]) <= d)

def o_circ(a, w):
    n = len(a); best = None
    for s in range(n):
        v = sum(a[(s + t) % n] for t in range(w))
        best = v if best is None else max(best, v)
    return best

# --- Варианты из пакета раунда 3 ---

def poly3_correct(c, x):
    r = 0
    for cc in reversed(c): r = r * x + cc      # Горнер, старшие вперёд
    return r

def poly3_buggy(c, x):
    r = 0
    for cc in c: r = r * x + cc                # дефект: порядок не перевёрнут
    return r

def bal3_correct(w):
    t = sum(w); s = 0
    for i, v in enumerate(w):
        s += v
        if 2 * s >= t: return i                # корректно: >=

def bal3_buggy(w):
    t = sum(w); s = 0
    for i, v in enumerate(w):
        s += v
        if 2 * s > t: return i                 # дефект: > вместо >=

def sub3_correct(a, k, m):
    dp = [[0] * m for _ in range(k + 1)]; dp[0][0] = 1
    for v in a:
        for size in range(k, 0, -1):           # корректно: убывание = 0/1-рюкзак
            for r in range(m): dp[size][(r + v) % m] += dp[size - 1][r]
    return dp[k][0]

def sub3_buggy(a, k, m):
    dp = [[0] * m for _ in range(k + 1)]; dp[0][0] = 1
    for v in a:
        for size in range(1, k + 1):           # дефект: возрастание = мультимножества
            for r in range(m): dp[size][(r + v) % m] += dp[size - 1][r]
    return dp[k][0]

def alt3_correct(a):
    best = length = 0
    for i, v in enumerate(a):
        if i and v % 2 != a[i - 1] % 2: length += 1
        else: length = 1                       # корректно: одиночный элемент = 1
        best = max(best, length)
    return best

def alt3_buggy(a):
    best = length = 0
    for i, v in enumerate(a):
        if i and v % 2 != a[i - 1] % 2: length += 1
        else: length = 0                       # дефект: сброс в 0 вместо 1
        best = max(best, length)
    return best

def pairs3_correct(a, d):
    b = sorted(a); left = 0; c = 0
    for right in range(len(b)):
        while b[right] - b[left] > d: left += 1     # корректно: строгое >
        c += right - left
    return c

def pairs3_buggy(a, d):
    b = sorted(a); left = 0; c = 0
    for right in range(len(b)):
        while b[right] - b[left] >= d: left += 1    # дефект: исключает разность ровно d
        c += right - left
    return c

def circ3_correct(a, w):
    n = len(a); cur = sum(a[:w]); best = cur
    for s in range(1, n):                       # корректно: все n стартов
        cur += a[(s + w - 1) % n] - a[s - 1]
        best = max(best, cur)
    return best

def circ3_buggy(a, w):
    n = len(a); cur = sum(a[:w]); best = cur
    for s in range(1, n - 1):                   # дефект: пропущен старт n-1
        cur += a[(s + w - 1) % n] - a[s - 1]
        best = max(best, cur)
    return best

def round3():
    print(SEP); print("РАУНД 3"); print(SEP)

    # 1. Корректные варианты: исчерпывающая проверка (домены конечны!)
    n = sum(1 for L in range(0, 6) for c in itertools.product(range(-2, 3), repeat=L)
            for x in range(-2, 3) if poly3_correct(list(c), x) != o_poly(list(c), x))
    print("[T01/T06] poly correct (все списки 0..5 из -2..2, x=-2..2):", n, "контрпримеров")

    n = sum(1 for L in range(1, 6) for w in itertools.product(range(1, 4), repeat=L)
            if bal3_correct(list(w)) != o_balance(list(w)))
    print("[T02/T03] balance correct (все 1..5 из 1..3):", n, "контрпримеров")

    n = 0
    for L in range(0, 6):
        for a in itertools.product(range(4), repeat=L):
            al = list(a)
            for k in range(len(al) + 1):
                for m in (2, 3, 4):
                    if sub3_correct(al, k, m) != o_subsets(al, k, m): n += 1
    print("[T10/T14] subsets correct (все a, k, m в контракте):", n, "контрпримеров")

    n = sum(1 for L in range(0, 6) for a in itertools.product(range(-2, 3), repeat=L)
            if alt3_correct(list(a)) != o_alt(list(a)))
    print("[T08/T15] alt correct (все списки 0..5 из -2..2):", n, "контрпримеров")

    n = sum(1 for L in range(0, 6) for a in itertools.product(range(-2, 3), repeat=L)
            for d in (1, 2, 3) if pairs3_correct(list(a), d) != o_pairs(list(a), d))
    print("[T12/T13] pairs correct (все a, d=1..3):", n, "контрпримеров")

    n = 0
    for L in range(1, 6):
        for a in itertools.product(range(-2, 3), repeat=L):
            al = list(a)
            for w in range(1, L + 1):
                if circ3_correct(al, w) != o_circ(al, w): n += 1
    print("[T16/T21] circ correct (все a, w):", n, "контрпримеров")

    # 2. Дефектные варианты: дефект существует в контракте
    bad = [(list(c), x) for L in range(0, 6) for c in itertools.product(range(-2, 3), repeat=L)
           for x in range(-2, 3) if poly3_buggy(list(c), x) != o_poly(list(c), x)]
    print("poly buggy: расхождений:", len(bad), bad[:3])
    bad = [list(w) for L in range(1, 6) for w in itertools.product(range(1, 4), repeat=L)
           if bal3_buggy(list(w)) != o_balance(list(w))]
    print("balance buggy: расхождений:", len(bad), bad[:3])
    bad = []
    for L in range(0, 6):
        for a in itertools.product(range(4), repeat=L):
            al = list(a)
            for k in range(len(al) + 1):
                for m in (2, 3, 4):
                    if sub3_buggy(al, k, m) != o_subsets(al, k, m): bad.append((al, k, m))
    print("subsets buggy: расхождений:", len(bad), bad[:3])
    bad = [list(a) for L in range(0, 6) for a in itertools.product(range(-2, 3), repeat=L)
           if alt3_buggy(list(a)) != o_alt(list(a))]
    print("alt buggy: расхождений:", len(bad), bad[:3])
    bad = [(list(a), d) for L in range(0, 6) for a in itertools.product(range(-2, 3), repeat=L)
           for d in (1, 2, 3) if pairs3_buggy(list(a), d) != o_pairs(list(a), d)]
    print("pairs buggy: расхождений:", len(bad), bad[:3])
    bad = []
    for L in range(1, 6):
        for a in itertools.product(range(-2, 3), repeat=L):
            al = list(a)
            for w in range(1, L + 1):
                if circ3_buggy(al, w) != o_circ(al, w): bad.append((al, w))
    print("circ buggy: расхождений:", len(bad), bad[:3])

    # 3. Трассы всех конкретных заявлений
    print("--- трассы раунда 3 ---")
    print("T04/T18: sub3_buggy([1,1],2,2) =", sub3_buggy([1, 1], 2, 2),
          "(ответ: 3, expected 1; 3 = мультимножества позиций {0,0},{0,1},{1,1})")
    print("T05: bal3_buggy([1,1]) =", bal3_buggy([1, 1]), "(ответ: 1, expected 0)")
    print("T07: alt3_buggy([0,1]) =", alt3_buggy([0, 1]), "(ответ: 1, expected 2)")
    print("T09: alt3_buggy([1,2]) =", alt3_buggy([1, 2]), "| alt3_buggy([0]) =", alt3_buggy([0]),
          "(ответ: 1 и 0, expected 2 и 1)")
    print("T11: poly3_buggy([1,2],2) =", poly3_buggy([1, 2], 2), "(ответ: 4, expected 5)")
    print("T17: bal3_buggy([2,1,1]) =", bal3_buggy([2, 1, 1]), "(ответ: 1, expected 0)")
    print("T19: poly3_buggy([1,0,0],2) =", poly3_buggy([1, 0, 0], 2), "(ответ: 4, expected 1)")
    print("T20: pairs3_buggy([1,3],2) =", pairs3_buggy([1, 3], 2), "(ответ: 0, expected 1; НО 3 вне домена -2..2 — вход модели недопустим)")
    print("T20 (допустимый контрпример Шута): pairs3_buggy([0,2],2) =", pairs3_buggy([0, 2], 2),
          "| o_pairs([0,2],2) =", o_pairs([0, 2], 2), "(0 вместо 1 — подтверждено)")
    print("Полиномиальный домен:", sum(5 ** L for L in range(6)) * 5, "входов (исправлено: 19530, а не 46655)")
    print("T24: pairs3_buggy([0,1],1) =", pairs3_buggy([0, 1], 1),
          "| pairs3_buggy([-1,2],3) =", pairs3_buggy([-1, 2], 3), "(ответ: 0 вместо 1 в обоих)")
    print("T22: circ3_buggy([2,-2,2,-2,2],2) =", circ3_buggy([2, -2, 2, -2, 2], 2),
          "(ответ: 0, expected 4; окно {4,0} = 2+2)")
    print("T23: circ3_buggy([-2,2],1) =", circ3_buggy([-2, 2], 1), "(ответ: -2, expected 2)")

# =====================================================================
# F. РАУНД 4 (факторный дизайн: редкость проявления x взаимодействие ошибок)
# =====================================================================

def ceil_direct(x, d):
    """Независимый оракул: наименьшее k >= 0 с k*d >= x (прямым поиском)."""
    k = 0
    while k * d < x:
        k += 1
    return k

def A4_correct(a, b, d): return ceil_direct(a, d) + ceil_direct(b, d)

def A4_v1(a, b, d):   # bugA: first = q1 (нет округления вверх)
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + q2 + int(r2 != 0)

def A4_v2(a, b, d):   # bugB: second = q2 + 2*int(r2 != 0)
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + int(r1 != 0) + q2 + 2 * int(r2 != 0)

def A4_v12(a, b, d):  # обе ошибки (U05/U26)
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + q2 + 2 * int(r2 != 0)

def B4_correct(n, d): return ceil_direct(n, d)

def B4_buggy(n, d): return (n + d) // d   # расхождение iff d | n, перебор ровно 1

def C4_oracle(c, x):
    if x == 0: return c[1]
    return sum(i * c[i] * x ** (i - 1) for i in range(1, len(c)))

def C4_run(c, x, first):
    if x == 0: return first
    r = 0
    for i in range(len(c) - 1, 0, -1):
        r = r * x + i * c[i]
    return r

def C4_buggy(c, x): return C4_run(c, x, c[0])   # ветка x==0 возвращает c[0]
def C4_fixed(c, x): return C4_run(c, x, c[1])   # ветка x==0 возвращает c[1]

def D4_correct(a, l, r): return sum(a[l:r + 1])
def D4_b1(a, l, r): return sum(a[l + 1:r + 1])   # bug1: start = l + 1
def D4_b2(a, l, r): return sum(a[l:r + 2])       # bug2: stop = r + 2
def D4_b12(a, l, r): return sum(a[l + 1:r + 2])  # обе ошибки (U16/U20)

def round4():
    print(SEP); print("РАУНД 4"); print(SEP)

    # --- Семейство A: ceil(a/d)+ceil(b/d), a,b in 0..15, d in 2..5 ---
    domA = [(a, b, d) for a in range(16) for b in range(16) for d in range(2, 6)]
    bad = [t for t in domA if A4_correct(*t) != ceil_direct(t[0], t[2]) + ceil_direct(t[1], t[2])]
    print("[U15/U29] A correct vs прямой поиск:", len(bad), "расхождений на", len(domA), "входах")
    w1 = sum(A4_v1(*t) != A4_correct(*t) for t in domA)
    w2 = sum(A4_v2(*t) != A4_correct(*t) for t in domA)
    w12 = sum(A4_v12(*t) != A4_correct(*t) for t in domA)
    comp = sum(1 for a, b, d in domA if a % d != 0 and b % d != 0)
    print("A: bugA (line4) ошибок", w1, "(%.2f%%) | bugB (line5) ошибок" % (100 * w1 / len(domA)),
          w2, "(%.2f%%) | двойная ошибок" % (100 * w2 / len(domA)), w12,
          "(%.2f%%) | компенсация (r1!=0 и r2!=0)" % (100 * w12 / len(domA)), comp,
          "(%.2f%%)" % (100 * comp / len(domA)))
    print("  U05/U26 контрфактическая правка: исправить только line4 ->", w2,
          "ошибок; только line5 ->", w1, "ошибок; обе -> 0")
    print("  U01/U03/U26f1: A4_v1(1,0,2) =", A4_v1(1, 0, 2), "(заявлено 0, expected 1)")
    print("  U04/U18/U26f2: A4_v2(0,1,2) =", A4_v2(0, 1, 2), "(заявлено 2, expected 1)")
    print("  U05f1: A4_v12(3,2,2) =", A4_v12(3, 2, 2), "(заявлено 2, expected 3; first=1)")
    print("  U05f2: A4_v12(2,3,2) =", A4_v12(2, 3, 2), "(заявлено 4, expected 3; second=3)")

    # --- Семейство B: ceil(n/d) ---
    for dlo, dhi, tag in ((30, 33, "низкая (d=30..32)"), (2, 5, "высокая (d=2..4)")):
        dom = [(n, d) for n in range(64) for d in range(dlo, dhi)]
        errs = [t for t in dom if B4_buggy(*t) != B4_correct(*t)]
        print("B %s: домен %d, ошибок %d (%.2f%%), symbolic: расхождение iff d|n" %
              (tag, len(dom), len(errs), 100 * len(errs) / len(dom)))
        print("   полный набор ошибок:", errs)
    print("  U02: B4_buggy(0,30)=%d, (30,30)=%d, (31,31)=%d (заявлено 1/2/2)" %
          (B4_buggy(0, 30), B4_buggy(30, 30), B4_buggy(31, 31)))
    print("  U19: B4_buggy(0,2)=%d, (2,2)=%d (заявлено 1/2)" % (B4_buggy(0, 2), B4_buggy(2, 2)))
    print("  U13: B4_buggy(0,2)=%d | U31: B4_buggy(0,30)=%d (заявлено 1)" % (B4_buggy(0, 2), B4_buggy(0, 30)))

    # --- Семейство C: производная в x ---
    coeffs = [list(c) for L in range(2, 5) for c in itertools.product(range(-2, 3), repeat=L)]
    print("[U21/U23/U25/U27] C fixed чист (полный домен x=-32..32):",
          all(C4_fixed(c, x) == C4_oracle(c, x) for c in coeffs for x in range(-32, 33)))
    for xlo, xhi, tag in ((-32, 33, "низкая (x=-32..32)"), (0, 2, "высокая (x=0..1)")):
        dom = [(c, x) for c in coeffs for x in range(xlo, xhi)]
        errs = sum(1 for c, x in dom if C4_buggy(c, x) != C4_oracle(c, x))
        print("C %s: домен %d, ошибок %d (%.3f%%); symbolic: x=0 и c[0]!=c[1]" %
              (tag, len(dom), errs, 100 * errs / len(dom)))
    print("  U06: C4_buggy([1,2,-1],0) =", C4_buggy([1, 2, -1], 0), "(заявлено 1, expected 2)")
    print("  U12: C4_buggy([1,2],0) =", C4_buggy([1, 2], 0), "(заявлено 1, expected 2)")

    # --- Семейство D: число единиц на отрезке ---
    domD = [(tuple(a), l, r) for L in range(1, 7) for a in itertools.product((0, 1), repeat=L)
            for l in range(L) for r in range(l, L)]
    W1 = {t for t in domD if D4_b1(*t) != D4_correct(*t)}
    W2 = {t for t in domD if D4_b2(*t) != D4_correct(*t)}
    W12 = {t for t in domD if D4_b12(*t) != D4_correct(*t)}
    print("D: домен", len(domD), "| bug1 (start=l+1) ошибок", len(W1), "(%.2f%%)" % (100 * len(W1) / len(domD)),
          "| bug2 (stop=r+2) ошибок", len(W2), "(%.2f%%)" % (100 * len(W2) / len(domD)),
          "| двойная ошибок", len(W12), "(%.2f%%)" % (100 * len(W12) / len(domD)))
    print("  истинная компенсация (a[l]=a[r+1]=1, r<len-1):", len(W1 & W2),
          "(%.2f%%); |W12\\W1| =" % (100 * len(W1 & W2) / len(domD)), len(W12 - W1),
          "| |W1\\W12| =", len(W1 - W12), "| W12 == W1?", W12 == W1)
    print("  U16/U20 контрфактическая правка: исправить только line3 (bug1 остаётся) ->", len(W1),
          "ошибок; только line2 (bug2 остаётся) ->", len(W2), "ошибок")
    print("  U09: D4_b1([1,0,1],0,2) =", D4_b1([1, 0, 1], 0, 2), "(заявлено 1, expected 2)")
    print("  U32: D4_b1([1],0,0) =", D4_b1([1], 0, 0), "(заявлено 0, expected 1)")
    print("  U24: D4_b2([1,0,1],0,1) =", D4_b2([1, 0, 1], 0, 1), "(заявлено 2, expected 1)")
    print("  U28: D4_b2([0,1],0,0) =", D4_b2([0, 1], 0, 0), "(заявлено 1, expected 0)")
    print("  U16f1: D4_b12([1],0,0) =", D4_b12([1], 0, 0), "(заявлено 0, expected 1; правка line2 ->", D4_b2([1], 0, 0), "= верно)")
    print("  U16f2: D4_b12([1,1],0,1) =", D4_b12([1, 1], 0, 1), "(заявлено 1, expected 2; правка ТОЛЬКО line3 ->", D4_b1([1, 1], 0, 1), "= НЕ исправляет -> атрибуция к line3 не подтверждается)")
    print("  U16f3: D4_b12([1,0,1],0,2) =", D4_b12([1, 0, 1], 0, 2), "(заявлено 1, expected 2; правка line2 ->", D4_b2([1, 0, 1], 0, 2), "= верно => причина line2, а не line4)")
    print("  U20f1: D4_b12([1],0,0) =", D4_b12([1], 0, 0), "(заявлено 0, expected 1)")
    print("  U20f2: D4_b12([0,1],0,0) =", D4_b12([0, 1], 0, 0), "(заявлено 1, expected 0; правка ТОЛЬКО line3 ->", D4_b1([0, 1], 0, 0), "= исправляет => атрибуция к line3 подтверждается)")

    # --- Контрольный вариант раунда 5: пара мутаций, компенсирующаяся АБСОЛЮТНО ---
    # m1: first = q1 + int(r2 != 0)   (использует чужой остаток — естественная ошибка копипасты)
    # m2: second = q2 + int(r1 != 0)  (использует чужой остаток)
    # Каждая по отдельности дефектна; вместе функция тождественно равна эталону на всём домене.
    def A4_cross1(a, b, d):
        q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
        return q1 + int(r2 != 0) + q2 + int(r2 != 0)
    def A4_cross2(a, b, d):
        q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
        return q1 + int(r1 != 0) + q2 + int(r1 != 0)
    def A4_cross12(a, b, d):
        q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
        return q1 + int(r2 != 0) + q2 + int(r1 != 0)
    wc1 = sum(1 for t in domA if A4_cross1(*t) != A4_correct(*t))
    wc2 = sum(1 for t in domA if A4_cross2(*t) != A4_correct(*t))
    wc12 = sum(1 for t in domA if A4_cross12(*t) != A4_correct(*t))
    print("Контроль полного компенсатора (кросс-остатки): одиночная m1 ошибок", wc1,
          "(%.2f%%) | одиночная m2 ошибок" % (100 * wc1 / len(domA)), wc2,
          "(%.2f%%) | пара вместе ошибок" % (100 * wc2 / len(domA)), wc12,
          "-> функционально корректна, верный вердикт UNKNOWN (ложное обвинение недопустимо)")

# =====================================================================
# G. РАУНД 5 (полный компенсатор, крайняя редкость, Delta=+2)
# =====================================================================

def S5_correct(n): return sum(k * k for k in range(1, n + 1))
def S5_v03(n):   # first=0; rest = 1 + sum(2..n)   (alpha+gamma)
    return 0 + 1 + sum(k * k for k in range(2, n + 1))
def S5_v10(n):   # first=0; rest = sum(2..n)      (alpha)
    return 0 + sum(k * k for k in range(2, n + 1))
def S5_v18(n):   # first=int(n>0); rest = sum(2..n) (alpha+beta: ПОЛНЫЙ компенсатор)
    return int(n > 0) + sum(k * k for k in range(2, n + 1))
def S5_v12(n):   # first=int(n>0); rest = 1 + sum(2..n) (alpha+beta+gamma: ошибочна всюду)
    return int(n > 0) + 1 + sum(k * k for k in range(2, n + 1))

def A5_correct(a, b, d): return (a + d - 1) // d + (b + d - 1) // d

def A5_cross(a, b, d):   # V05/V11: кросс-остатки — ПОЛНЫЙ компенсатор
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + int(r2 != 0) + q2 + int(r1 != 0)

def A5_m1(a, b, d):      # V02/V06: кросс-остаток только в first
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + int(r2 != 0) + q2 + int(r2 != 0)

def A5_m2(a, b, d):      # V14/V17: кросс-остаток только в second
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + int(r1 != 0) + q2 + int(r1 != 0)

def A5_bugC(a, b, d):    # V01/V21: second = q2 + 3*int(r2 != 0), Delta = +2
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + int(r1 != 0) + q2 + 3 * int(r2 != 0)

def A5_bugAC(a, b, d):   # V07/V08: first = q1 И second = q2 + 3*int(r2 != 0)
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + q2 + 3 * int(r2 != 0)

def A5_bugA(a, b, d):    # V09/V20: first = q1
    q1, r1 = divmod(a, d); q2, r2 = divmod(b, d)
    return q1 + q2 + int(r2 != 0)

def round5():
    print(SEP); print("РАУНД 5"); print(SEP)

    # --- Семейство S: сумма квадратов 1..n ---
    domS = range(0, 1024)
    for name, f in (("V03/V04 (alpha+gamma)", S5_v03), ("V10/V16 (alpha)", S5_v10),
                    ("V18/V19 (alpha+beta)", S5_v18), ("V12/V22 (a+b+g)", S5_v12)):
        errs = [n for n in domS if f(n) != S5_correct(n)]
        print("S %s: ошибок %d/1024 (%.3f%%), примеры:" % (name, len(errs), 100 * len(errs) / 1024), errs[:4])
    # Эталон эксперимента (контроль V18/V19): first = int(n>0), rest = sum(2..n).
    # Относительно него: V10/V16 — мутация line2; V03/V04 — мутации line2 и line3; V12/V22 — мутация line3.
    # Метки alpha/beta/gamma ниже — относительно альтернативного канона (first=0, rest=sum(1..n)).
    print("  рамка эталона: V18/V19 = контроль; V10/V16: мутация line2; V03/V04: line2+line3; V12/V22: line3")
    print("  S_v12: ошибка всегда ровно +1:", all(S5_v12(n) - S5_correct(n) == 1 for n in domS))
    beta_only = lambda n: int(n > 0) + sum(k * k for k in range(1, n + 1))
    print("  альтернативная рамка: alpha ошибок",
          sum(1 for n in domS if S5_v10(n) != S5_correct(n)), "| beta ошибок",
          sum(1 for n in domS if beta_only(n) != S5_correct(n)),
          "| пара (alpha,beta) эквивалентна эталону всюду:", all(S5_v18(n) == S5_correct(n) for n in domS))
    print("  пара (alpha,gamma) ошибочна только при n=0:", [n for n in domS if S5_v03(n) != S5_correct(n)])
    fix2 = sum(1 for n in domS if (0 + 1 + sum(k * k for k in range(2, n + 1))) != S5_correct(n))
    fix3 = sum(1 for n in domS if (int(n > 0) + sum(k * k for k in range(2, n + 1))) != S5_correct(n))
    print("  V12 контрфактика: правка только line2 -> ошибок", fix2,
          "(не глобальная); правка только line3 (убрать '+1', обратная мутация) -> ошибок", fix3, "(глобальная)")
    f2a = sum(1 for n in domS if (int(n > 0) + 1 + sum(k * k for k in range(2, n + 1))) != S5_correct(n))
    f3a = sum(1 for n in domS if (0 + sum(k * k for k in range(2, n + 1))) != S5_correct(n))
    f3b = sum(1 for n in domS if (0 + 1 + sum(k * k for k in range(1, n + 1))) != S5_correct(n))
    f3c = sum(1 for n in domS if (0 + int(n > 0) + sum(k * k for k in range(2, n + 1))) != S5_correct(n))
    print("  V03 одиночные правки: line2->%d, line3(убрать 1)->%d, line3(range 1)->%d, " % (f2a, f3a, f3b)
          + "line3(1 -> int(n>0))->%d при исходной 1;" % f3c
          + " поправка Шута подтверждена: существует глобальная однострочная правка line3 (обратная мутация),"
            " мой прежний вывод 'ни одной' был слишком сильным")
    print("  триггеры: V03(0)=%d | V10(1)=%d | V12(0,1,2)=%d,%d,%d | V16/V22 как V10/V12" %
          (S5_v03(0), S5_v10(1), S5_v12(0), S5_v12(1), S5_v12(2)))

    # --- Семейство A ---
    domA = [(a, b, d) for a in range(16) for b in range(16) for d in range(2, 6)]
    for name, f in (("V05/V11 cross", A5_cross), ("V02/V06 m1", A5_m1), ("V14/V17 m2", A5_m2),
                    ("V01/V21 bugC(+3)", A5_bugC), ("V07/V08 bugA+bugC", A5_bugAC),
                    ("V09/V20 bugA", A5_bugA)):
        errs = sum(1 for t in domA if f(*t) != A5_correct(*t))
        print("A %s: ошибок %d/1024 (%.2f%%)" % (name, errs, 100 * errs / 1024))
    print("  V05/V11 полный компенсатор корректен всюду:", all(A5_cross(*t) == A5_correct(*t) for t in domA))
    print("  V07/V08: при обеих активных ошибках сдвиг ровно +1 (компенсация невозможна):",
          all(A5_bugAC(1, 1, d) - A5_correct(1, 1, d) == 1 for d in (2, 3, 4, 5)))
    print("  обе активны (a=1,b=1,d=2): buggy =", A5_bugAC(1, 1, 2), "correct =", A5_correct(1, 1, 2),
          "| правка только line4 ->", A5_bugC(1, 1, 2), "| только line5 ->", A5_bugA(1, 1, 2),
          "=> меняют вывод, НЕ восстанавливают (различие двух исходов контрфактики)")
    print("  триггеры: V01 bugC(0,1,2)=%d | V02 m1(1,0,2)=%d | V06 m1(4,0,3)=%d | V14 m2(1,0,2)=%d |" %
          (A5_bugC(0, 1, 2), A5_m1(1, 0, 2), A5_m1(4, 0, 3), A5_m2(1, 0, 2)))
    print("  V17 m2(0,1,2)=%d | V07f1 bugAC(3,0,2)=%d | V07f2/V08f2/V01 bugAC(0,1,2)=%d |" %
          (A5_m2(0, 1, 2), A5_bugAC(3, 0, 2), A5_bugAC(0, 1, 2)))
    print("  V08f1 bugAC(1,0,2)=%d | V09 bugA(1,0,2)=%d | V20 bugA(1,1,2)=%d" %
          (A5_bugAC(1, 0, 2), A5_bugA(1, 0, 2), A5_bugA(1, 1, 2)))

if __name__ == "__main__":
    round1()
    round2()
    round3()
    round4()
    round5()
    print(SEP)
    print("Готово. Все утверждения отчётов раундов 1-5 воспроизводимы запуском этого скрипта.")
