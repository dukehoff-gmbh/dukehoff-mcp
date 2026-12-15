/*
 * Copyright 2026 Dukehoff GmbH
 * SPDX-License-Identifier: Apache-2.0
 */
package com.dukehoff.mcp.tools;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;
import org.junit.Test;

public class ApplyRuleToolTest {

    @Test
    public void validRulesPass() {
        assertNull(ApplyRuleTool.checkSyntax("$s.length() == 0 :: $s instanceof java.lang.String => $s.isEmpty() ;;"));
        assertNull(ApplyRuleTool.checkSyntax("new java.lang.Integer($v) => java.lang.Integer.valueOf($v) ;;"));
        assertNull(ApplyRuleTool.checkSyntax("java.util.Objects.equals($a, $b) ;;"));
        assertNull(ApplyRuleTool.checkSyntax("$list.foo($args$) => $list.bar($args$) ;; $x == null ;;"));
        assertNull(ApplyRuleTool.checkSyntax("if ($c) { $then; } else { $else; } => if (!$c) { $else; } else { $then; } ;;"));
    }

    @Test
    public void brokenPatternIsReported() {
        String message = ApplyRuleTool.checkSyntax("$a.foo((( => bar ;;");
        assertNotNull(message);
        assertTrue(message, message.contains("$a.foo((("));
    }

    @Test
    public void brokenReplacementIsReported() {
        String message = ApplyRuleTool.checkSyntax("$a.foo() => $a.bar(( ;;");
        assertNotNull(message);
        assertTrue(message, message.contains("$a.bar(("));
    }

    @Test
    public void wildcardInConditionIsRefused() {
        String message = ApplyRuleTool.unsupported("$a.size() == 0 :: $a instanceof java.util.Collection => $a.isEmpty() ;;\n"
                + "Joiner.on($s).join($p) :: $p instanceof java.lang.Iterable<? extends java.lang.CharSequence> => String.join($s, $p) ;;");
        assertNotNull(message);
        assertTrue(message, message.startsWith("Rule 2 has a wildcard type"));
        // a ? outside conditions (a conditional expression, a string) is fine
        assertNull(ApplyRuleTool.unsupported("$c ? $a : $b :: $c instanceof boolean => java.util.Objects.requireNonNullElse($a, $b) ;;"));
        assertNull(ApplyRuleTool.unsupported("$x.matches(\"<?\") :: $x instanceof java.lang.String => false ;;"));
        assertNull(ApplyRuleTool.unsupported("$p :: $p instanceof java.lang.Iterable<java.lang.String> => $p ;;"));
    }

    @Test
    public void importsTheRewriteLeftUnusedAreRemoved() {
        String before = """
                package a;

                import static com.google.common.base.Preconditions.checkArgument;

                import com.google.common.base.Strings;
                import com.google.common.base.Joiner;
                import java.util.List;
                import java.util.Map;

                class A {
                    // Joiner is mentioned here
                    boolean f(String s, List<String> l) { checkArgument(true); return Strings.isNullOrEmpty(s); }
                }
                """;
        String after = before.replace("checkArgument(true); ", "").replace("Strings.isNullOrEmpty(s)", "(s == null || s.isEmpty())");
        assertEquals("""
                package a;

                import com.google.common.base.Joiner;
                import java.util.List;
                import java.util.Map;

                class A {
                    // Joiner is mentioned here
                    boolean f(String s, List<String> l) { return (s == null || s.isEmpty()); }
                }
                """, ApplyRuleTool.withoutStaleImports(before, after));
        // a qualified name does not use the import of the same simple name
        assertEquals("class A { boolean b = java.util.Objects.equals(1, 2); }\n",
                ApplyRuleTool.withoutStaleImports("import x.Objects;\nclass A { boolean b = Objects.equal(1, 2); }\n",
                        "import x.Objects;\nclass A { boolean b = java.util.Objects.equals(1, 2); }\n"));
        // nothing left unused: unchanged, blank lines included
        String kept = "package a;\n\n\nimport java.util.List;\nclass A { List<String> l; }\n";
        assertSame(kept, ApplyRuleTool.withoutStaleImports(kept, kept));
        // CRLF files keep their line ends
        assertEquals("package a;\r\n\r\nclass A {}\r\n",
                ApplyRuleTool.withoutStaleImports("package a;\r\n\r\nimport x.Y;\r\nclass A { Y y; }\r\n", "package a;\r\n\r\nimport x.Y;\r\nclass A {}\r\n"));
    }

    @Test
    public void everyPackLoadsAndParses() throws Exception {
        for (String name : ApplyRuleTool.PACKS.keySet()) {
            ApplyRuleTool.Pack pack = ApplyRuleTool.Pack.load(name);
            assertNotNull(name, pack);
            assertTrue(name + " has rules", pack.rules().split(";;").length > 5);
            assertTrue(name + " has notes", !pack.notes().isEmpty());
            assertTrue(name + ": no comment left in the rules", !pack.rules().contains("#"));
            if (name.equals("jakarta")) {
                // generated, hundreds of rules: check their one form instead of parsing each with javac
                for (String rule : pack.rules().split(";;")) {
                    if (!rule.isBlank()) {
                        assertTrue(rule, rule.strip().matches("javax\\.[\\w.]+ => jakarta\\.[\\w.]+"));
                    }
                }
            } else {
                assertNull(name, ApplyRuleTool.checkSyntax(pack.rules()));
            }
            assertNull(name, ApplyRuleTool.unsupported(pack.rules()));
        }
        assertNull(ApplyRuleTool.Pack.load("../junit5"));
        assertNull(ApplyRuleTool.Pack.load("nonsense"));
    }
}
