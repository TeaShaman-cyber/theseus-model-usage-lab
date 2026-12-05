import python

from Call c, Attribute member, string operation
where
  c.getFunc() = member and
  (
    member.getName() = ["request", "getresponse", "close", "connect", "shutdown",
      "readline", "read1", "monotonic"] and operation = member.getName()
    or
    member.getName() = "callback" and
    c.getArg(0).(Attribute).getName() = "close" and operation = "register-close"
  )
select c.getLocation().getFile().getRelativePath() as path,
  c.getLocation().getStartLine() as line, operation
