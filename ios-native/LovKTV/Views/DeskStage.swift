import SwiftUI

/// 点歌台顶部"舞台"：正在唱的大卡。已点面板在顶部时展开，
/// 下滑队列或切到其他面板时收成紧凑条。霓虹只开在这一张卡上：
/// 正在唱时描边缓慢呼吸，暂停 / 空闲时熄灭。
struct DeskStage: View {
  let now: Song?
  let paused: Bool
  let roomCode: String
  var coverURL: URL?
  var nextTitle: String?
  let expanded: Bool
  var onToggle: () -> Void
  var onSkip: () -> Void
  var onExpand: () -> Void

  @Namespace private var ns

  private var radius: CGFloat { expanded ? 24 : KTVLayout.cardRadius }
  private var singing: Bool { now != nil && !paused }
  private var seed: String { now?.displayTitle ?? "♪" }

  var body: some View {
    Group {
      if expanded { expandedBody } else { compactBody }
    }
    .padding(expanded ? 16 : 10)
    .frame(maxWidth: .infinity, alignment: .leading)
    .background { background }
    .clipShape(RoundedRectangle(cornerRadius: radius, style: .continuous))
    .overlay { NeonRim(lit: singing, radius: radius) }
    .animation(.spring(duration: 0.38, bounce: 0.18), value: expanded)
    .animation(.easeInOut(duration: 0.4), value: seed)
  }

  // MARK: - 展开态

  private var expandedBody: some View {
    VStack(alignment: .leading, spacing: 14) {
      HStack(alignment: .center, spacing: 14) {
        ArtView(seed: seed, size: 92, url: coverURL)
          .opacity(now == nil ? 0.45 : 1)
          .shadow(color: .black.opacity(0.45), radius: 14, y: 6)
          .matchedGeometryEffect(id: "art", in: ns)
        VStack(alignment: .leading, spacing: 6) {
          statusLine
          Text(now?.displayTitle ?? "还没在唱")
            .font(KTVType.display)
            .lineLimit(2)
            .minimumScaleFactor(0.8)
            .matchedGeometryEffect(id: "title", in: ns, properties: .position)
          Text(now?.displayArtist ?? "从曲库点一首开唱")
            .font(.subheadline.weight(.medium))
            .foregroundStyle(.white.opacity(0.7))
            .lineLimit(1)
        }
      }
      HStack(spacing: 10) {
        nextLine
        Spacer(minLength: 8)
        skipButton(size: 44)
        playButton(size: 56)
      }
    }
  }

  private var nextLine: some View {
    HStack(spacing: 6) {
      Text("下一首")
        .font(.caption2.weight(.bold))
        .foregroundStyle(.white.opacity(0.5))
      Text(nextTitle ?? "队列空了")
        .font(.system(.footnote, design: .rounded, weight: .semibold))
        .foregroundStyle(.white.opacity(nextTitle == nil ? 0.4 : 0.85))
        .lineLimit(1)
    }
    .accessibilityElement(children: .combine)
  }

  // MARK: - 紧凑态

  private var compactBody: some View {
    HStack(spacing: 10) {
      Button(action: onExpand) {
        HStack(spacing: 10) {
          ArtView(seed: seed, size: 38, url: coverURL)
            .opacity(now == nil ? 0.4 : 1)
            .matchedGeometryEffect(id: "art", in: ns)
          VStack(alignment: .leading, spacing: 2) {
            statusLine
            Text(now.map { "\($0.displayTitle) · \($0.displayArtist)" } ?? "还没在唱 · 从曲库点一首")
              .font(.system(.subheadline, design: .rounded, weight: .semibold))
              .lineLimit(1)
              .matchedGeometryEffect(id: "title", in: ns, properties: .position)
          }
          Spacer(minLength: 6)
        }
        .contentShape(Rectangle())
      }
      .buttonStyle(.plain)
      .accessibilityHint("展开正在唱")
      skipButton(size: 32)
      playButton(size: 32)
    }
  }

  // MARK: - 部件

  private var statusLine: some View {
    HStack(spacing: 6) {
      NeonTag(text: now == nil ? "空闲" : paused ? "已暂停" : "正在唱",
              color: now == nil ? .secondary : paused ? .orange : KTV.lime)
      Text("房间 \(roomCode)")
        .font(KTVType.meta.monospaced())
        .foregroundStyle(.secondary)
    }
  }

  private func playButton(size: CGFloat) -> some View {
    Button(action: onToggle) {
      Image(systemName: paused ? "play.fill" : "pause.fill")
        .font(.system(size: size * 0.4, weight: .bold))
        .foregroundStyle(.white)
        .frame(width: size, height: size)
        .background {
          Circle().fill(KTV.accent)
            .shadow(color: KTV.pink.opacity(singing ? 0.55 : 0.25), radius: size * 0.18, y: 2)
        }
        .contentTransition(.symbolEffect(.replace))
        .frame(minWidth: KTVLayout.hitTarget, minHeight: KTVLayout.hitTarget)
        .contentShape(Circle())
    }
    .buttonStyle(.ktvPress)
    .matchedGeometryEffect(id: "play", in: ns)
    .disabled(now == nil)
    .opacity(now == nil ? 0.45 : 1)
    .accessibilityLabel(paused ? "继续" : "暂停")
  }

  private func skipButton(size: CGFloat) -> some View {
    Button(action: onSkip) {
      Image(systemName: "forward.fill")
        .font(.system(size: size * 0.4, weight: .bold))
        .foregroundStyle(.white.opacity(0.8))
        .frame(width: size, height: size)
        .background(Circle().fill(Color.white.opacity(0.09)))
        .frame(minWidth: KTVLayout.hitTarget, minHeight: KTVLayout.hitTarget)
        .contentShape(Circle())
    }
    .buttonStyle(.ktvPress)
    .matchedGeometryEffect(id: "skip", in: ns)
    .accessibilityLabel("切歌")
  }

  /// 展开态：封面取色铺底 + 放大模糊封面；紧凑态：普通卡片底。
  private var background: some View {
    ZStack {
      KTV.card
      if expanded {
        let colors = ArtPalette.colors(for: seed)
        LinearGradient(colors: colors.map { $0.opacity(now == nil ? 0.18 : 0.5) },
                       startPoint: .topLeading, endPoint: .bottomTrailing)
        ArtView(seed: seed, size: 320, url: coverURL)
          .blur(radius: 50)
          .opacity(now == nil ? 0.15 : 0.55)
          .offset(x: -60, y: -40)
        // 下半部压暗，保证文字和按钮对比度
        LinearGradient(colors: [.black.opacity(0.05), .black.opacity(0.55)],
                       startPoint: .top, endPoint: .bottom)
      }
    }
    .allowsHitTesting(false)
    .transition(.opacity)
  }
}

// MARK: - 霓虹描边：正在唱时呼吸，否则一道细边

private struct NeonRim: View {
  let lit: Bool
  let radius: CGFloat
  @Environment(\.accessibilityReduceMotion) private var reduceMotion

  private var gradient: AngularGradient {
    AngularGradient(colors: [KTV.pink, KTV.violet, KTV.cyan, KTV.pink], center: .center)
  }

  var body: some View {
    if lit && !reduceMotion {
      PhaseAnimator([false, true]) { on in
        rim(glow: on ? 1 : 0.4)
      } animation: { _ in .easeInOut(duration: 1.8) }
    } else {
      rim(glow: lit ? 0.75 : 0)
    }
  }

  private func rim(glow: Double) -> some View {
    let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
    return ZStack {
      shape.stroke(Color.white.opacity(0.08), lineWidth: 1)
      shape.stroke(gradient, lineWidth: 1.5).opacity(0.35 + 0.65 * glow)
      shape.stroke(gradient, lineWidth: 6).blur(radius: 10).opacity(0.7 * glow)
    }
    .allowsHitTesting(false)
    .accessibilityHidden(true)
  }
}
