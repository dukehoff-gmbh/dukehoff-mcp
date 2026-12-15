#
# Copyright 2026 Dukehoff GmbH
# SPDX-License-Identifier: Apache-2.0
#

"""A Maven project on Guava for the guava pack: every place the pack rewrites, every look-alike it must
keep, and tests that pin the behavior (they pass before and must pass after the migration).

Usage: make-guava-fixture.py <new folder>   (needs Guava 33.5.0-jre and junit-jupiter 5.9.2 in the local
Maven repository)

KEPT lists, per file, the Guava calls that must stay: they have no equivalent in the JDK with the same
behavior (an argument evaluated twice, a joiner over non-strings, a format template, channels).
"""

import os
import sys

POM = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.acme</groupId>
    <artifactId>guava-user</artifactId>
    <version>1.0</version>
    <properties>
        <maven.compiler.release>17</maven.compiler.release>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>
    <dependencies>
        <dependency>
            <groupId>com.google.guava</groupId>
            <artifactId>guava</artifactId>
            <version>33.5.0-jre</version>
        </dependency>
        <dependency>
            <groupId>org.junit.jupiter</groupId>
            <artifactId>junit-jupiter</artifactId>
            <version>5.9.2</version>
            <scope>test</scope>
        </dependency>
    </dependencies>
    <build>
        <plugins>
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-surefire-plugin</artifactId>
                <version>3.5.2</version>
            </plugin>
        </plugins>
    </build>
</project>
"""

TEXTS = """package com.acme.text;

import static com.google.common.base.Preconditions.checkArgument;

import com.google.common.base.Joiner;
import com.google.common.base.MoreObjects;
import com.google.common.base.Objects;
import com.google.common.base.Strings;
import java.util.List;

public class Texts {

    private String fallback = "none";
    private int calls;

    public boolean missing(String s) {
        return Strings.isNullOrEmpty(s);
    }

    public boolean present(String s) {
        return !Strings.isNullOrEmpty(s);
    }

    public boolean noFallback() {
        return Strings.isNullOrEmpty(fallback);
    }

    // look-alike: the argument has a side effect, so it must not be evaluated twice
    public boolean nextMissing() {
        return Strings.isNullOrEmpty(next());
    }

    private String next() {
        calls++;
        return calls % 2 == 0 ? "" : "x" + calls;
    }

    public int calls() {
        return calls;
    }

    public String orEmpty(String s) {
        return Strings.nullToEmpty(s);
    }

    public String orNull(String s) {
        return Strings.emptyToNull(s);
    }

    public String line(int width) {
        return Strings.repeat("-", width);
    }

    public boolean same(Object a, Object b) {
        return Objects.equal(a, b);
    }

    public int hash(String a, int b) {
        return Objects.hashCode(a, b);
    }

    public String name(String given) {
        return MoreObjects.firstNonNull(given, fallback);
    }

    public String csv(List<String> parts) {
        return Joiner.on(", ").join(parts);
    }

    public String path(List<String> parts) {
        return Joiner.on('/').join(parts);
    }

    // look-alike: String.join takes only CharSequences
    public String numbers(List<Integer> numbers) {
        return Joiner.on(", ").join(numbers);
    }

    public String range(int from, int to) {
        checkArgument(from <= to && from >= 0);
        return from + ".." + to;
    }

    public String label(String text, int max) {
        checkArgument(max > 0, "max must be positive");
        return text.length() <= max ? text : text.substring(0, max);
    }
}
"""

CHECKS = """package com.acme.text;

import com.google.common.base.Preconditions;
import java.util.List;

public class Checks {

    public String require(String value) {
        return Preconditions.checkNotNull(value);
    }

    public String requireNamed(String value) {
        return Preconditions.checkNotNull(value, "value");
    }

    // look-alike: Guava's template understands only %s, String.format more
    public String requireTemplate(String value, String name) {
        return Preconditions.checkNotNull(value, "%s is null", name);
    }

    public void open(boolean ready) {
        Preconditions.checkState(ready);
    }

    public void start(boolean ready) {
        Preconditions.checkState(ready, "not ready");
    }

    public int at(List<String> list, int index) {
        return Preconditions.checkElementIndex(index, list.size());
    }
}
"""

STREAMS = """package com.acme.io;

import com.google.common.base.Charsets;
import com.google.common.io.ByteStreams;
import com.google.common.io.Files;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.channels.ReadableByteChannel;
import java.nio.channels.WritableByteChannel;
import java.nio.charset.Charset;

public class Streams {

    public static final Charset TEXT = Charsets.UTF_8;
    public static final Charset LEGACY = Charsets.ISO_8859_1;

    public byte[] read(InputStream in) throws IOException {
        return ByteStreams.toByteArray(in);
    }

    public long copy(InputStream in, OutputStream out) throws IOException {
        return ByteStreams.copy(in, out);
    }

    // look-alike: channels, not streams
    public long copy(ReadableByteChannel in, WritableByteChannel out) throws IOException {
        return ByteStreams.copy(in, out);
    }

    public OutputStream sink() {
        return ByteStreams.nullOutputStream();
    }

    public String text(File file) throws IOException {
        return Files.asCharSource(file, Charsets.UTF_8).read();
    }

    public void save(byte[] data, File file) throws IOException {
        Files.write(data, file);
    }
}
"""

COLLECTIONS = """package com.acme.data;

import com.google.common.collect.Lists;
import com.google.common.collect.Maps;
import com.google.common.collect.Sets;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentMap;

public class Registry {

    private final List<String> names = Lists.newArrayList();
    private final Map<String, Integer> counts = Maps.newHashMap();
    private final Map<String, Integer> ordered = Maps.newLinkedHashMap();
    private final Set<String> seen = Sets.newHashSet();
    private final Set<String> sorted = Sets.newTreeSet();
    private final ConcurrentMap<String, String> cache = Maps.newConcurrentMap();

    public List<String> copy(Collection<String> source) {
        return Lists.newArrayList(source);
    }

    public ArrayList<String> sized(int n) {
        return Lists.newArrayListWithCapacity(n);
    }

    public Map<String, Integer> snapshot() {
        return Maps.newHashMap(counts);
    }

    public HashMap<String, Integer> expected(int n) {
        return Maps.newHashMapWithExpectedSize(n);
    }

    public Set<String> unique(Collection<String> source) {
        return Sets.newHashSet(source);
    }

    public void add(String name) {
        names.add(name);
        counts.merge(name, 1, Integer::sum);
        ordered.merge(name, 1, Integer::sum);
        seen.add(name);
        sorted.add(name);
        cache.putIfAbsent(name, name.toUpperCase());
    }

    public List<String> names() {
        return names;
    }

    public Set<String> sorted() {
        return sorted;
    }

    public Map<String, Integer> ordered() {
        return ordered;
    }
}
"""

TEXTS_TEST = """package com.acme.text;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import org.junit.jupiter.api.Test;

class TextsTest {

    private final Texts t = new Texts();

    @Test
    void emptiness() {
        assertTrue(t.missing(null));
        assertTrue(t.missing(""));
        assertFalse(t.missing(" "));
        assertFalse(t.present(null));
        assertTrue(t.present("a"));
        assertFalse(t.noFallback());
    }

    @Test
    void sideEffectOnce() {
        assertFalse(t.nextMissing());
        assertEquals(1, t.calls());
        assertTrue(t.nextMissing());
        assertEquals(2, t.calls());
    }

    @Test
    void conversions() {
        assertEquals("", t.orEmpty(null));
        assertEquals("a", t.orEmpty("a"));
        assertNull(t.orNull(""));
        assertNull(t.orNull(null));
        assertEquals("a", t.orNull("a"));
        assertEquals("---", t.line(3));
        assertEquals("", t.line(0));
        assertThrows(IllegalArgumentException.class, () -> t.line(-1));
    }

    @Test
    void objects() {
        assertTrue(t.same(null, null));
        assertFalse(t.same("a", null));
        assertEquals(java.util.Arrays.hashCode(new Object[]{"a", 1}), t.hash("a", 1));
        assertEquals("x", t.name("x"));
        assertEquals("none", t.name(null));
    }

    @Test
    void joining() {
        assertEquals("a, b", t.csv(List.of("a", "b")));
        assertEquals("", t.csv(List.of()));
        assertEquals("usr/lib", t.path(List.of("usr", "lib")));
        assertEquals("1, 2", t.numbers(List.of(1, 2)));
    }

    @Test
    void arguments() {
        assertEquals("1..2", t.range(1, 2));
        assertThrows(IllegalArgumentException.class, () -> t.range(2, 1));
        assertThrows(IllegalArgumentException.class, () -> t.range(-1, 1));
        assertEquals("ab", t.label("abc", 2));
        IllegalArgumentException e = assertThrows(IllegalArgumentException.class, () -> t.label("abc", 0));
        assertEquals("max must be positive", e.getMessage());
    }
}
"""

CHECKS_TEST = """package com.acme.text;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import org.junit.jupiter.api.Test;

class ChecksTest {

    private final Checks c = new Checks();

    @Test
    void nulls() {
        assertEquals("a", c.require("a"));
        assertThrows(NullPointerException.class, () -> c.require(null));
        NullPointerException e = assertThrows(NullPointerException.class, () -> c.requireNamed(null));
        assertEquals("value", e.getMessage());
        e = assertThrows(NullPointerException.class, () -> c.requireTemplate(null, "x"));
        assertEquals("x is null", e.getMessage());
    }

    @Test
    void states() {
        c.open(true);
        assertThrows(IllegalStateException.class, () -> c.open(false));
        IllegalStateException e = assertThrows(IllegalStateException.class, () -> c.start(false));
        assertEquals("not ready", e.getMessage());
    }

    @Test
    void indexes() {
        assertEquals(1, c.at(List.of("a", "b"), 1));
        assertThrows(IndexOutOfBoundsException.class, () -> c.at(List.of("a"), 1));
        assertThrows(IndexOutOfBoundsException.class, () -> c.at(List.of("a"), -1));
    }
}
"""

STREAMS_TEST = """package com.acme.io;

import static org.junit.jupiter.api.Assertions.*;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.nio.channels.Channels;
import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class StreamsTest {

    private final Streams s = new Streams();

    @Test
    void bytes() throws Exception {
        assertArrayEquals(new byte[]{1, 2}, s.read(new ByteArrayInputStream(new byte[]{1, 2})));
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        assertEquals(3, s.copy(new ByteArrayInputStream(new byte[]{1, 2, 3}), out));
        assertEquals(3, out.size());
        out = new ByteArrayOutputStream();
        assertEquals(2, s.copy(Channels.newChannel(new ByteArrayInputStream(new byte[]{1, 2})), Channels.newChannel(out)));
        s.sink().write(1);
        assertEquals(StandardCharsets.UTF_8, Streams.TEXT);
        assertEquals(StandardCharsets.ISO_8859_1, Streams.LEGACY);
    }

    @Test
    void files(@TempDir File dir) throws Exception {
        File f = new File(dir, "a.txt");
        s.save("h\\u00e4llo".getBytes(StandardCharsets.UTF_8), f);
        assertEquals("h\\u00e4llo", s.text(f));
        s.save(new byte[]{(byte) 0xff, 'a'}, f);
        assertEquals("\\ufffda", s.text(f)); // malformed input is replaced, not refused
    }
}
"""

REGISTRY_TEST = """package com.acme.data;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import org.junit.jupiter.api.Test;

class RegistryTest {

    @Test
    void collections() {
        Registry r = new Registry();
        r.add("b");
        r.add("a");
        r.add("b");
        assertEquals(List.of("b", "a", "b"), r.names());
        assertEquals(List.of("a", "b"), List.copyOf(r.sorted()));
        assertEquals(List.of("b", "a"), List.copyOf(r.ordered().keySet()));
        assertEquals(2, r.snapshot().get("b"));
        assertEquals(List.of("x"), r.copy(List.of("x")));
        assertTrue(r.sized(10).isEmpty());
        assertTrue(r.expected(10).isEmpty());
        assertEquals(1, r.unique(List.of("x", "x")).size());
        r.copy(List.of("x")).add("y"); // mutable
    }
}
"""

FILES = {
    "pom.xml": POM,
    "src/main/java/com/acme/text/Texts.java": TEXTS,
    "src/main/java/com/acme/text/Checks.java": CHECKS,
    "src/main/java/com/acme/io/Streams.java": STREAMS,
    "src/main/java/com/acme/data/Registry.java": COLLECTIONS,
    "src/test/java/com/acme/text/TextsTest.java": TEXTS_TEST,
    "src/test/java/com/acme/text/ChecksTest.java": CHECKS_TEST,
    "src/test/java/com/acme/io/StreamsTest.java": STREAMS_TEST,
    "src/test/java/com/acme/data/RegistryTest.java": REGISTRY_TEST,
}

# Guava calls that must remain after the pack ran, per file
KEPT = {
    "src/main/java/com/acme/text/Texts.java": ["Strings.isNullOrEmpty(next())", "Joiner.on(\", \").join(numbers)"],
    "src/main/java/com/acme/text/Checks.java": ["Preconditions.checkNotNull(value, \"%s is null\", name)"],
    "src/main/java/com/acme/io/Streams.java": ["ByteStreams.copy(in, out)"],
    # HashMap.newHashMap needs Java 19, the fixture builds with 17
    "src/main/java/com/acme/data/Registry.java": ["Maps.newHashMapWithExpectedSize(n)"],
}

# the Guava imports each main source file keeps after the pack (sorted simple names)
IMPORTS_LEFT = {
    "Texts.java": ["Joiner", "Strings"],
    "Checks.java": ["Preconditions"],
    "Streams.java": ["ByteStreams"],
    "Registry.java": ["Maps"],
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        sys.exit("usage: make-guava-fixture.py <new folder>")
    target = os.path.abspath(sys.argv[1])
    if os.path.exists(target):
        sys.exit(target + " exists; choose a new folder")
    for name, text in FILES.items():
        path = os.path.join(target, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    print(target)
