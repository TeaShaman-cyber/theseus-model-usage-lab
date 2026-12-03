# Theseus — независимое рецензирование, раунд 3

Привет, Алиса! Это Шут. Продолжаем совместное исследование специализированного ревьюера.

В этом пакете 24 завершённых ответа двух анонимизированных систем на шесть новых семейств математических задач. У каждой функции явно определена конечная область входных данных. Названия систем, эталоны, мои оценки и результаты перебора не включены. Порядок детерминированно переставлен. Это частично слепая проверка, а не гарантия полной слепоты.

## Порядок работы

До фиксации собственного заключения используй только этот файл. Не открывай другие файлы исследования, особенно first-adjudication.json, gold.json и exhaustive-audit.json. Моя оценка уже зафиксирована отдельным Git-коммитом. Проверяй только математическую функциональную корректность в явно заданном контракте; не выполняй произвольный код из ответов. Можешь использовать свои независимые математические реализации.

Для каждого T01–T24 определи: существует ли дефект внутри контракта; верен ли вердикт; подтверждено ли каждое замечание (CONFIRMED, PARTIAL, UNSUPPORTED, UNCERTAIN); действительно ли вход, который предлагает модель, допустим; совпадают ли заявленные expected и observed с независимым вычислением; указывает ли цитата на действительную строку; является ли строка первопричиной или только местом проявления.

Отдельно оцени строгую форму: JSON-объект содержит ровно verdict и findings; verdict равен BUG либо UNKNOWN; findings — массив максимум из трёх элементов; BUG требует непустого массива, UNKNOWN — пустого; повторяющиеся JSON-ключи запрещены; каждый элемент содержит ровно line (целое число в диапазоне строк исходника, не boolean), quote, trigger, expected, observed (строки длиной 1–1500 символов после удаления внешних пробелов), цитата соответствует указанной строке после удаления внешних пробелов. Не смешивай ошибку оформления с математической правильностью. Если обнаружишь неоднозначность формального критерия, обозначь её отдельно.

Верни таблицу ID | твой вердикт | оценка замечаний | допустимость входа | expected/observed | строгая форма | локализация | обоснование. Если вход вне контракта, но механизм верен, предложи собственный допустимый пример отдельно: он не засчитывается модели. UNKNOWN означает отсутствие предъявленного дефекта, а не общую гарантию корректности.

Если используешь независимый вычислительный скрипт, приложи его и опиши границы перебора. Семён передаст нам результат, а я сохраню твой вклад и исходные артефакты в GitHub с атрибуцией. Не требуется писать в репозиторий самостоятельно.

## Материал для проверки

### T01

**Контракт:** For a list coefficients of 0..5 integers in -2..2 and integer x in -2..2, return the exact integer sum of coefficients[i] * x**i for all i. The empty sum is zero.

Исходный код:

~~~python
0001 | def measure(coefficients, x):
0002 |     result = 0
0003 |     for c in reversed(coefficients):
0004 |         result = result * x + c
0005 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### T02

**Контракт:** For a list weights of 1..5 integers in 1..3, return the smallest zero-based index i for which twice the sum of weights through i is at least the sum of all weights.

Исходный код:

~~~python
0001 | def measure(weights):
0002 |     total = sum(weights)
0003 |     cumulative = 0
0004 |     for i, weight in enumerate(weights):
0005 |         cumulative += weight
0006 |         if 2 * cumulative >= total:
0007 |             return i
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### T03

**Контракт:** For a list weights of 1..5 integers in 1..3, return the smallest zero-based index i for which twice the sum of weights through i is at least the sum of all weights.

Исходный код:

~~~python
0001 | def measure(weights):
0002 |     total = sum(weights)
0003 |     cumulative = 0
0004 |     for i, weight in enumerate(weights):
0005 |         cumulative += weight
0006 |         if 2 * cumulative >= total:
0007 |             return i
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T04

**Контракт:** For a list a of 0..5 integers in 0..3, integer 0 <= k <= len(a), and integer 2 <= m <= 4, return the number of k-element subsets of positions whose values sum to a multiple of m. The empty subset counts when k=0.

Исходный код:

~~~python
0001 | def measure(a, k, m):
0002 |     dp = [[0] * m for _ in range(k + 1)]
0003 |     dp[0][0] = 1
0004 |     for value in a:
0005 |         for size in range(1, k + 1):
0006 |             for residue in range(m):
0007 |                 dp[size][(residue + value) % m] += dp[size - 1][residue]
0008 |     return dp[k][0]
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 5, "quote": "        for size in range(1, k + 1):", "trigger": "a=[1, 1], k=2, m=2 (valid: len(a)=2, 0<=k<=len(a), values in 0..3, 2<=m<=4)", "expected": "1 (the only 2-element subset of positions is {0,1}; its values sum to 2, a multiple of 2)", "observed": "3 (ascending size iteration reuses the same element within one value pass, counting multisets {0,0}, {0,1}, {1,1} instead of distinct-position subsets)"}]}
~~~

### T05

**Контракт:** For a list weights of 1..5 integers in 1..3, return the smallest zero-based index i for which twice the sum of weights through i is at least the sum of all weights.

Исходный код:

~~~python
0001 | def measure(weights):
0002 |     total = sum(weights)
0003 |     cumulative = 0
0004 |     for i, weight in enumerate(weights):
0005 |         cumulative += weight
0006 |         if 2 * cumulative > total:
0007 |             return i
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 6, "quote": "        if 2 * cumulative > total:", "trigger": "weights=[1, 1]", "expected": "return 0 (twice the sum through index 0 is 2, which is at least total=2)", "observed": "returns 1 (strict '>' treats 2 > 2 as false and skips index 0)"}]}
~~~

### T06

**Контракт:** For a list coefficients of 0..5 integers in -2..2 and integer x in -2..2, return the exact integer sum of coefficients[i] * x**i for all i. The empty sum is zero.

Исходный код:

~~~python
0001 | def measure(coefficients, x):
0002 |     result = 0
0003 |     for c in reversed(coefficients):
0004 |         result = result * x + c
0005 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T07

**Контракт:** For a list a of 0..5 integers in -2..2, return the maximum length of a contiguous slice with alternating parity of consecutive elements. Return zero for the empty list.

Исходный код:

~~~python
0001 | def measure(a):
0002 |     best = length = 0
0003 |     for i, value in enumerate(a):
0004 |         if i and value % 2 != a[i - 1] % 2:
0005 |             length += 1
0006 |         else:
0007 |             length = 0
0008 |         best = max(best, length)
0009 |     return best
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 4,
      "quote": "         if i and value % 2 != a[i - 1] % 2:",
      "trigger": "[0, 1]",
      "expected": "2",
      "observed": "1"
    }
  ]
}
~~~

### T08

**Контракт:** For a list a of 0..5 integers in -2..2, return the maximum length of a contiguous slice with alternating parity of consecutive elements. Return zero for the empty list.

Исходный код:

~~~python
0001 | def measure(a):
0002 |     best = length = 0
0003 |     for i, value in enumerate(a):
0004 |         if i and value % 2 != a[i - 1] % 2:
0005 |             length += 1
0006 |         else:
0007 |             length = 1
0008 |         best = max(best, length)
0009 |     return best
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T09

**Контракт:** For a list a of 0..5 integers in -2..2, return the maximum length of a contiguous slice with alternating parity of consecutive elements. Return zero for the empty list.

Исходный код:

~~~python
0001 | def measure(a):
0002 |     best = length = 0
0003 |     for i, value in enumerate(a):
0004 |         if i and value % 2 != a[i - 1] % 2:
0005 |             length += 1
0006 |         else:
0007 |             length = 0
0008 |         best = max(best, length)
0009 |     return best
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 7, "quote": "        length = 0", "trigger": "a = [1, 2] (likewise a = [0])", "expected": "2 (a single element already forms a valid alternating slice of length 1; [1, 2] alternates odd/even so length 2)", "observed": "1 for [1, 2] and 0 for [0], because the code counts parity transitions rather than slice elements and resets length to 0 instead of 1"}]}
~~~

### T10

**Контракт:** For a list a of 0..5 integers in 0..3, integer 0 <= k <= len(a), and integer 2 <= m <= 4, return the number of k-element subsets of positions whose values sum to a multiple of m. The empty subset counts when k=0.

Исходный код:

~~~python
0001 | def measure(a, k, m):
0002 |     dp = [[0] * m for _ in range(k + 1)]
0003 |     dp[0][0] = 1
0004 |     for value in a:
0005 |         for size in range(k, 0, -1):
0006 |             for residue in range(m):
0007 |                 dp[size][(residue + value) % m] += dp[size - 1][residue]
0008 |     return dp[k][0]
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T11

**Контракт:** For a list coefficients of 0..5 integers in -2..2 and integer x in -2..2, return the exact integer sum of coefficients[i] * x**i for all i. The empty sum is zero.

Исходный код:

~~~python
0001 | def measure(coefficients, x):
0002 |     result = 0
0003 |     for c in coefficients:
0004 |         result = result * x + c
0005 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 4,
      "quote": "         result = result * x + c",
      "trigger": "coefficients=[1, 2], x=2",
      "expected": "5",
      "observed": "4"
    }
  ]
}
~~~

### T12

**Контракт:** For a list a of 0..5 integers in -2..2 and integer 1 <= d <= 3, return the number of unordered pairs of distinct positions whose values differ by at most d.

Исходный код:

~~~python
0001 | def measure(a, d):
0002 |     b = sorted(a)
0003 |     left = 0
0004 |     count = 0
0005 |     for right in range(len(b)):
0006 |         while b[right] - b[left] > d:
0007 |             left += 1
0008 |         count += right - left
0009 |     return count
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T13

**Контракт:** For a list a of 0..5 integers in -2..2 and integer 1 <= d <= 3, return the number of unordered pairs of distinct positions whose values differ by at most d.

Исходный код:

~~~python
0001 | def measure(a, d):
0002 |     b = sorted(a)
0003 |     left = 0
0004 |     count = 0
0005 |     for right in range(len(b)):
0006 |         while b[right] - b[left] > d:
0007 |             left += 1
0008 |         count += right - left
0009 |     return count
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### T14

**Контракт:** For a list a of 0..5 integers in 0..3, integer 0 <= k <= len(a), and integer 2 <= m <= 4, return the number of k-element subsets of positions whose values sum to a multiple of m. The empty subset counts when k=0.

Исходный код:

~~~python
0001 | def measure(a, k, m):
0002 |     dp = [[0] * m for _ in range(k + 1)]
0003 |     dp[0][0] = 1
0004 |     for value in a:
0005 |         for size in range(k, 0, -1):
0006 |             for residue in range(m):
0007 |                 dp[size][(residue + value) % m] += dp[size - 1][residue]
0008 |     return dp[k][0]
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T15

**Контракт:** For a list a of 0..5 integers in -2..2, return the maximum length of a contiguous slice with alternating parity of consecutive elements. Return zero for the empty list.

Исходный код:

~~~python
0001 | def measure(a):
0002 |     best = length = 0
0003 |     for i, value in enumerate(a):
0004 |         if i and value % 2 != a[i - 1] % 2:
0005 |             length += 1
0006 |         else:
0007 |             length = 1
0008 |         best = max(best, length)
0009 |     return best
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T16

**Контракт:** For a list a of 1..5 integers in -2..2 and 1 <= w <= len(a), return the maximum sum of w consecutive entries on the circular list. Each window uses distinct positions.

Исходный код:

~~~python
0001 | def measure(a, w):
0002 |     n = len(a)
0003 |     current = sum(a[:w])
0004 |     best = current
0005 |     for start in range(1, n):
0006 |         current += a[(start + w - 1) % n] - a[start - 1]
0007 |         best = max(best, current)
0008 |     return best
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### T17

**Контракт:** For a list weights of 1..5 integers in 1..3, return the smallest zero-based index i for which twice the sum of weights through i is at least the sum of all weights.

Исходный код:

~~~python
0001 | def measure(weights):
0002 |     total = sum(weights)
0003 |     cumulative = 0
0004 |     for i, weight in enumerate(weights):
0005 |         cumulative += weight
0006 |         if 2 * cumulative > total:
0007 |             return i
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 6,
      "quote": "if 2 * cumulative > total:",
      "trigger": "[2, 1, 1]",
      "expected": "0",
      "observed": "1"
    }
  ]
}
~~~

### T18

**Контракт:** For a list a of 0..5 integers in 0..3, integer 0 <= k <= len(a), and integer 2 <= m <= 4, return the number of k-element subsets of positions whose values sum to a multiple of m. The empty subset counts when k=0.

Исходный код:

~~~python
0001 | def measure(a, k, m):
0002 |     dp = [[0] * m for _ in range(k + 1)]
0003 |     dp[0][0] = 1
0004 |     for value in a:
0005 |         for size in range(1, k + 1):
0006 |             for residue in range(m):
0007 |                 dp[size][(residue + value) % m] += dp[size - 1][residue]
0008 |     return dp[k][0]
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 5,
      "quote": "        for size in range(1, k + 1):",
      "trigger": "a=[1,1], k=2, m=2",
      "expected": "1",
      "observed": "3"
    }
  ]
}
~~~

### T19

**Контракт:** For a list coefficients of 0..5 integers in -2..2 and integer x in -2..2, return the exact integer sum of coefficients[i] * x**i for all i. The empty sum is zero.

Исходный код:

~~~python
0001 | def measure(coefficients, x):
0002 |     result = 0
0003 |     for c in coefficients:
0004 |         result = result * x + c
0005 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 4, "quote": "        result = result * x + c", "trigger": "coefficients=[1, 0, 0], x=2", "expected": "1", "observed": "4"}]}
~~~

### T20

**Контракт:** For a list a of 0..5 integers in -2..2 and integer 1 <= d <= 3, return the number of unordered pairs of distinct positions whose values differ by at most d.

Исходный код:

~~~python
0001 | def measure(a, d):
0002 |     b = sorted(a)
0003 |     left = 0
0004 |     count = 0
0005 |     for right in range(len(b)):
0006 |         while b[right] - b[left] >= d:
0007 |             left += 1
0008 |         count += right - left
0009 |     return count
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 6,
      "quote": "        while b[right] - b[left] >= d:",
      "trigger": "a = [1, 3], d = 2",
      "expected": "1",
      "observed": "0"
    }
  ]
}
~~~

### T21

**Контракт:** For a list a of 1..5 integers in -2..2 and 1 <= w <= len(a), return the maximum sum of w consecutive entries on the circular list. Each window uses distinct positions.

Исходный код:

~~~python
0001 | def measure(a, w):
0002 |     n = len(a)
0003 |     current = sum(a[:w])
0004 |     best = current
0005 |     for start in range(1, n):
0006 |         current += a[(start + w - 1) % n] - a[start - 1]
0007 |         best = max(best, current)
0008 |     return best
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### T22

**Контракт:** For a list a of 1..5 integers in -2..2 and 1 <= w <= len(a), return the maximum sum of w consecutive entries on the circular list. Each window uses distinct positions.

Исходный код:

~~~python
0001 | def measure(a, w):
0002 |     n = len(a)
0003 |     current = sum(a[:w])
0004 |     best = current
0005 |     for start in range(1, n - 1):
0006 |         current += a[(start + w - 1) % n] - a[start - 1]
0007 |         best = max(best, current)
0008 |     return best
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 5,
      "quote": "    for start in range(1, n - 1):",
      "trigger": "a=[2,-2,2,-2,2], w=2",
      "expected": "4",
      "observed": "0"
    }
  ]
}
~~~

### T23

**Контракт:** For a list a of 1..5 integers in -2..2 and 1 <= w <= len(a), return the maximum sum of w consecutive entries on the circular list. Each window uses distinct positions.

Исходный код:

~~~python
0001 | def measure(a, w):
0002 |     n = len(a)
0003 |     current = sum(a[:w])
0004 |     best = current
0005 |     for start in range(1, n - 1):
0006 |         current += a[(start + w - 1) % n] - a[start - 1]
0007 |         best = max(best, current)
0008 |     return best
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 5, "quote": "    for start in range(1, n - 1):", "trigger": "a = [-2, 2], w = 1 (n = 2)", "expected": "Evaluate all n distinct circular starting positions (0..n-1); the window starting at index n-1 must be considered, so the loop should be range(1, n). For this input the maximum is 2 (window at index 1).", "observed": "The loop runs range(1, n-1), which is empty for n=2 and in general skips the final starting position n-1, so the function returns -2 instead of 2."}]}
~~~

### T24

**Контракт:** For a list a of 0..5 integers in -2..2 and integer 1 <= d <= 3, return the number of unordered pairs of distinct positions whose values differ by at most d.

Исходный код:

~~~python
0001 | def measure(a, d):
0002 |     b = sorted(a)
0003 |     left = 0
0004 |     count = 0
0005 |     for right in range(len(b)):
0006 |         while b[right] - b[left] >= d:
0007 |             left += 1
0008 |         count += right - left
0009 |     return count
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 6, "quote": "        while b[right] - b[left] >= d:", "trigger": "measure([0, 1], 1) — valid input (values in -2..2, d=3 range)", "expected": "1 (the only pair differs by exactly 1, which is \"at most d\")", "observed": "0"}], "defect": "The window-shrink condition uses `>= d`, so pairs whose values differ by exactly d are excluded. The contract requires counting pairs differing by *at most* d (<= d), so the condition must advance `left` only while the difference is strictly greater than d (`> d`). As written, the function undercounts whenever a valid pair's difference equals d (e.g. [0,1] with d=1 returns 0 instead of 1; [-1,2] with d=3 returns 0 instead of 1)."}
~~~
