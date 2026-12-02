ThisBuild / scalaVersion := "2.13.16"

name := "best-deal"
version := "1.0-SNAPSHOT"

libraryDependencies += "com.lihaoyi" %% "ujson" % "3.3.1"

Compile / run / mainClass := Some("com.stripe.interview.BestDeal")
