import type { QuestionMedia as QuestionMediaContract } from "@/lib/contracts";

const SAFE_DELIVERY_PATH = /^assessments\/[0-9a-f-]{36}\/items\/[A-Za-z0-9_-]{43}\/media\/[a-z0-9._/-]+\.png\/$/;

function mediaSource(deliveryPath: string) {
  return SAFE_DELIVERY_PATH.test(deliveryPath)
    ? `/api/backend/${deliveryPath}`
    : null;
}

export function QuestionMedia({ media }: { media: QuestionMediaContract[] }) {
  if (media.length === 0) return null;
  return (
    <div className="question-media-list">
      {media.map((asset) => {
        const src = mediaSource(asset.delivery_path);
        if (!src || asset.kind !== "IMAGE" || asset.mime_type !== "image/png") return null;
        return (
          <figure className="question-media" key={asset.delivery_path}>
            {/* Question assets are authenticated same-origin responses, not public optimizer inputs. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={src}
              alt={asset.alt_text}
              width={asset.width}
              height={asset.height}
              loading="eager"
              decoding="async"
            />
            <figcaption>
              <span>{asset.caption}</span>
              <small>{asset.provenance_label}</small>
            </figcaption>
          </figure>
        );
      })}
    </div>
  );
}
